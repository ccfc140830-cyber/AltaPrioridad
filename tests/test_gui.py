import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))  # raiz del repo
import os, shutil, subprocess, tempfile, time, winreg
import tkinter as tk
tmp = tempfile.mkdtemp(prefix="prio_gui_")
os.environ["LOCALAPPDATA"] = tmp                       # no tocar perfiles.json ni respaldos reales
os.environ["PRIORIDAD_TEST_KEY"] = r"Software\AltaPrioridadTest"
os.environ["PRIORIDAD_TEST_TASK"] = "AltaPrioridadPrueba"   # nunca tocar la tarea real
import prioridad as ui, prio_core as core, prio_profiles as pp

gdir = os.path.join(tmp, "Juegos", "GameX"); os.makedirs(gdir)
exes = {n: os.path.join(gdir, n) for n in ("gamex.exe", "otro.exe", "otro2.exe")}
for p in exes.values():
    shutil.copy(os.path.join(os.environ["WINDIR"], "System32", "PING.EXE"), p)
procs = [subprocess.Popen([p, "-n", "90", "127.0.0.1"], stdout=subprocess.DEVNULL) for p in exes.values()]
time.sleep(0.6)

def cleanup_reg():
    base = r"Software\AltaPrioridadTest"
    for exe in ("gamex.exe", "otro.exe", "otro2.exe"):
        for path in (f"{base}\\{exe}\\PerfOptions", f"{base}\\{exe}"):
            try: winreg.DeleteKeyEx(winreg.HKEY_CURRENT_USER, path, core.VIEW, 0)
            except OSError: pass
    try: winreg.DeleteKeyEx(winreg.HKEY_CURRENT_USER, base, core.VIEW, 0)
    except OSError: pass

def click_check(tree, iid):
    tree.see(iid); tree.update()
    x, y, w, h = tree.bbox(iid, "#0")
    tree.event_generate("<Button-1>", x=x + 8, y=y + h // 2)
    tree.update()

try:
    cleanup_reg()
    app = ui.App(); app.update(); app.engine.alive = {pid: (pp_, e) for pid, pp_, e in core.process_info()}
    app.refresh_panel(); app.update()

    # --- panel visible, lista procesos con casillas ---
    assert app.body.winfo_ismapped() and app.panel_open
    names = set(app.pp.get_children())
    assert {"gamex.exe", "otro.exe", "otro2.exe"} <= names, names
    assert "csrss.exe" not in names, "procesos del sistema ocultos por defecto"
    print("panel lista procesos OK:", len(names))

    # --- casillas: clic en casilla, encabezado y espacio ---
    click_check(app.pp, "otro.exe")
    assert app.pp.checked() == ["otro.exe"], app.pp.checked()
    assert app.pp.item("otro.exe", "text") == ui.CHK_ON
    click_check(app.pp, "otro.exe"); assert app.pp.checked() == []
    app.pp.toggle_all(); assert len(app.pp.checked()) == len(app.pp.get_children())
    assert app.pp.heading("#0", "text") == ui.CHK_ON
    app.pp.toggle_all(); assert app.pp.checked() == []
    print("casillas OK (clic, encabezado)")

    # --- plegar / desplegar ---
    w0, nb0 = app.winfo_width(), app.nb.winfo_width()
    app.toggle_panel(); app.update()
    assert not app.body.winfo_ismapped() and app.pdata["panel"] is False
    w1 = app.winfo_width(); assert w1 == w0 - (app.panel_w - ui.STRIP_W), (w0, w1)
    assert abs(app.nb.winfo_width() - nb0) <= 3, "plegar no cambia el panel general"
    app.toggle_panel(); app.update()
    assert app.body.winfo_ismapped() and app.winfo_width() == w0
    print("plegar/desplegar OK:", w0, "->", w1, "->", w0)

    # --- divisor arrastrable: el ancho del panel es independiente del panel general ---
    d0 = app.dock.winfo_width(); assert abs(d0 - app.panel_w) <= 2, (d0, app.panel_w)
    sx, sy = app.paned.sash_coord(0)
    app.paned.sash_place(0, sx - 100, sy); app.update(); app.sync_from_sash()
    d1 = app.dock.winfo_width()
    assert d1 >= d0 + 90 and app.winfo_width() == w0, (d0, d1)
    assert app.nb.winfo_width() <= nb0 - 90, "el panel general cede ancho"
    assert pp.load()["panel_w"] == d1 == app.panel_w, "ancho recordado"
    app.toggle_panel(); app.update(); app.toggle_panel(); app.update()
    assert abs(app.dock.winfo_width() - d1) <= 2, "al reabrir usa el ancho elegido"
    app.paned.sash_place(0, app.paned.sash_coord(0)[0] + 100, sy); app.update(); app.sync_from_sash()
    assert abs(app.dock.winfo_width() - d0) <= 4
    print("divisor ajustable OK:", d0, "->", d1, "->", app.dock.winfo_width())

    # --- ordenar por columna ---
    box, t = ui.tree_box(app.nb, [("n", "Nombre", 100), ("c", "Cant.", 50), ("p", "Prioridad", 80)])
    rows = [("a", ("beta", 10, "Alta")), ("b", ("alfa", 9, "Normal")), ("c", ("Gamma", 100, "Baja"))]
    t.set_rows(rows)
    t.sort_by("n"); assert list(t.get_children()) == ["b", "a", "c"], "texto sin distinguir mayusculas"
    assert "▲" in t.heading("n", "text")
    t.sort_by("n"); assert list(t.get_children()) == ["c", "a", "b"] and "▼" in t.heading("n", "text")
    t.sort_by("c"); assert list(t.get_children()) == ["b", "a", "c"], "numerico, no alfabetico"
    t.sort_by("p"); assert list(t.get_children()) == ["c", "b", "a"], "prioridades por rango"
    t.sort_by("c")
    t.set_rows([("a", ("beta", 1000, "Alta")), ("b", ("alfa", 9, "Normal")), ("c", ("Gamma", 100, "Baja"))])
    assert list(t.get_children()) == ["b", "c", "a"], "set_rows conserva el orden elegido"
    # clic real en el encabezado
    t.sort_by("n"); t.sort_by("n")             # descendente
    box.place(x=0, y=0, width=300, height=120); app.update()
    t.event_generate("<Button-1>", x=44 + 100 + 20, y=8); t.event_generate("<ButtonRelease-1>", x=44 + 100 + 20, y=8)
    t.update()
    assert t._sort == ("c", False), t._sort
    box.destroy()
    for tr in (app.rt, app.pt, app.tt, app.ct, app.pp):
        for col in tr["columns"]:
            assert tr.heading(col, "command"), (tr, col)
            tr.sort_by(col); tr.sort_by(col)
            assert "▼" in tr.heading(col, "text")
        tr._sort = None; tr._arrows()
    print("ordenar por columna OK (todas las listas)")

    # --- el panel sigue habilitado al cambiar a la pestana Perfiles ---
    first = app.pp.get_children()[0]
    app.nb.select(1); app.update()
    assert app.pp._enabled and not app.btn_add.instate(["disabled"]) and not app.pq_entry.instate(["disabled"])
    assert "Desactivado" not in app.target_var.get()
    click_check(app.pp, first); assert app.pp.checked() == [first], "casilla activa en Perfiles"
    app.pp.uncheck([first])
    app.nb.select(0); app.update()
    print("panel habilitado en Perfiles OK")

    # --- pestana registro: agregar con flecha, doble clic y quitar ---
    app.prio.set("Alta")
    app.pp.toggle("otro.exe", True); app.pp.toggle("otro2.exe", True)
    app.panel_add(); app.update()
    assert core.list_entries() == {"otro.exe": "Alta", "otro2.exe": "Alta"}, core.list_entries()
    assert core.get_class_flag(procs[1].pid) == 0x80, "aplica en vivo"
    assert "otro.exe" not in app.pp.get_children(), "agregados salen del panel"
    assert set(app.rt.get_children()) == {"otro.exe", "otro2.exe"}
    class Ev: pass                          # event_generate no admite Double-1
    # doble clic sobre la casilla: solo marca, no agrega
    first = app.pp.get_children()[0]
    app.pp.see(first); app.update()
    bx, by, bw, bh = app.pp.bbox(first, "#0")
    ev0 = Ev(); ev0.x, ev0.y = bx + 8, by + bh // 2
    n0 = len(core.list_entries())
    app.pp._dbl(ev0)
    assert app.pp.checked() == [first] and len(core.list_entries()) == n0, "doble clic en casilla solo marca"
    app.pp.uncheck([first])
    # doble clic en el nombre: agrega
    app.pp.see("gamex.exe"); app.update()
    x, y, w, h = app.pp.bbox("gamex.exe", "exe")
    ev = Ev(); ev.x, ev.y = x + 10, y + h // 2
    app.pp._dbl(ev); app.update()
    assert "gamex.exe" in core.list_entries(), "doble clic agrega"
    # quitar con flecha: marca en la lista de destino
    app.rt.toggle("otro.exe", True); app.rt.toggle("gamex.exe", True)
    ui.messagebox.askyesno = lambda *a, **k: True
    app.panel_remove(); app.update()
    assert core.list_entries() == {"otro2.exe": "Alta"}, core.list_entries()
    assert "otro.exe" in app.pp.get_children(), "quitados vuelven al panel"
    print("registro: flecha agregar, doble clic y quitar OK")
    app.rt.toggle("otro2.exe", True); app.remove(); app.update()
    assert core.list_entries() == {}

    # --- pestana perfiles ---
    app.pdata["profiles"].append(pp.new_profile("GameX", ["gamex.exe"], lower_others=False))
    app.pdata["watch"] = False; app.watch.set(False)
    app.nb.select(1); app.update()
    app.refresh_profiles(); app.pt.selection_set("GameX"); app.update()
    assert app.cur_profile()["name"] == "GameX"
    assert [app.tt.set(i, "exe") for i in app.tt.get_children()] == ["gamex.exe"]
    assert "perfiles nuevos" in app.target_var.get()
    assert "gamex.exe" not in app.pp.get_children(), "ejecutables de perfiles existentes salen del panel"
    # panel: Agregar crea un perfil NUEVO y pide el nombre (duplicado y vacio se rechazan)
    answers = iter(["gamex", "  ", "Mi Juego"])
    asked = []
    ui.simpledialog.askstring = lambda *a, **k: (asked.append(k.get("initialvalue")), next(answers))[1]
    shown = []
    ui.messagebox.showerror = lambda *a, **k: shown.append(a[1])
    app.pp.toggle("otro.exe", True); app.pp.toggle("otro2.exe", True)
    app.panel_add(); app.update()
    assert asked[0] == "otro" and len(shown) == 2, (asked, shown)
    assert [p["name"] for p in app.pdata["profiles"]] == ["GameX", "Mi Juego"]
    assert app.pdata["profiles"][1]["triggers"] == ["otro.exe", "otro2.exe"]
    assert app.cur_profile()["name"] == "Mi Juego", "el perfil nuevo queda seleccionado"
    assert "otro.exe" not in app.pp.get_children() and app.pp.checked() == []
    assert pp.load()["profiles"][1]["name"] == "Mi Juego", "guardado en disco"
    # cancelar el nombre: no crea nada y el proceso sigue en el panel
    c = app.pp.get_children()[0]; cexe = app.pp.set(c, "exe")
    ui.simpledialog.askstring = lambda *a, **k: None
    app.panel_add([cexe]); app.update()
    assert len(app.pdata["profiles"]) == 2 and c in app.pp.get_children()
    # doble clic en un proceso: tambien crea perfil y pide nombre
    ui.simpledialog.askstring = lambda *a, **k: "Doble"
    app.pp.see(c); app.update()
    x, y, w, h = app.pp.bbox(c, "exe")
    ev = Ev(); ev.x, ev.y = x + 10, y + h // 2
    app.pp._dbl(ev); app.update()
    assert [p["name"] for p in app.pdata["profiles"]] == ["GameX", "Mi Juego", "Doble"]
    assert app.pdata["profiles"][2]["triggers"] == [cexe] and c not in app.pp.get_children()
    # Quitar en Perfiles: elimina los perfiles marcados (con confirmacion)
    app.pt.toggle("Doble", True); app.panel_remove(); app.update()
    assert [p["name"] for p in app.pdata["profiles"]] == ["GameX", "Mi Juego"]
    assert c in app.pp.get_children(), "sus procesos vuelven al panel"
    print("perfiles: el panel crea perfiles nuevos pidiendo nombre OK")
    # botones locales de la pestana (selector modal sustituido por una lista fija)
    app.pt.selection_set("GameX"); app.update()
    class FakePick:
        def __init__(self, master): self.result = ["otro.exe", "otro2.exe", "GameX.exe"]
    ui.PickProcess = FakePick; app.wait_window = lambda d: None
    app.prof_add_triggers(); app.update()
    assert app.cur_profile()["triggers"] == ["gamex.exe", "otro.exe", "otro2.exe"], app.cur_profile()["triggers"]
    app.tt.toggle("otro.exe", True); app.prof_remove_triggers(); app.update()
    assert app.cur_profile()["triggers"] == ["gamex.exe", "otro2.exe"]
    app.tt.toggle("gamex.exe", True); app.tt.toggle("otro2.exe", True)
    shown.clear()
    app.prof_remove_triggers(); assert shown and len(app.cur_profile()["triggers"]) == 2, "no deja perfil vacio"
    app.tt.uncheck(["gamex.exe", "otro2.exe"])
    print("perfiles: botones locales agregan/quitan ejecutables OK")

    # --- casillas en perfiles: activar/desactivar y crear varios desde detectados ---
    app.pt.toggle("GameX", True); app.prof_toggle()
    assert app.pdata["profiles"][0]["enabled"] is False
    app.prof_toggle(); assert app.pdata["profiles"][0]["enabled"] is True
    app.engine.candidates = lambda profiles: [("a.exe", r"C:\x\a.exe"), ("b.exe", r"C:\x\b.exe")]
    app.refresh_profiles(); app.ct.toggle_all()
    assert len(app.ct.checked()) == 2
    app.prof_from_candidates()
    assert {p["name"] for p in app.pdata["profiles"]} == {"GameX", "Mi Juego", "a", "b"}
    app.pt.uncheck(["GameX"]); app.pt.toggle("a", True); app.pt.toggle("b", True)
    app.prof_delete(); assert [p["name"] for p in app.pdata["profiles"]] == ["GameX", "Mi Juego"]
    print("perfiles: casillas en todas las listas OK")

    # --- iniciar con Windows (casilla): crea/borra la tarea y revierte si falla ---
    calls = []
    ui.startup.enable = lambda highest=True: (calls.append("on"), (True, ""))[1]
    ui.startup.disable = lambda: (calls.append("off"), (True, ""))[1]
    app.autostart.set(True); app.autostart_changed()
    assert calls == ["on"] and "Windows" in app.status.get() and app.autostart.get() is True
    app.autostart.set(False); app.autostart_changed()
    assert calls == ["on", "off"] and app.autostart.get() is False
    ui.startup.enable = lambda highest=True: (False, "Acceso denegado")
    shown.clear()
    app.autostart.set(True); app.autostart_changed()
    assert app.autostart.get() is False and shown, "si falla, la casilla se revierte y avisa"
    assert ui.already_running() is False and ui.already_running() is True, "una sola instancia"
    print("iniciar con Windows (casilla) y una sola instancia OK")

    # --- persistencia del panel ---
    app.toggle_panel(); assert pp.load()["panel"] is False

    # --- cerrar con la X: preguntar, segundo plano (icono en la bandeja) o cerrar del todo ---
    import prio_tray as pt
    assert app.tray is not None and not app.tray.exists()
    def wait(cond, secs=3.0):               # deja correr el bucle de Tk (el sondeo de la bandeja es de 300 ms)
        end = time.time() + secs
        while not cond() and time.time() < end:
            app.update(); time.sleep(0.05)
        return cond()
    app.wait_window = lambda d: None
    def dialog(result, remember=False):
        class D:
            def __init__(self, master): self.result, self.remember = result, remember
        ui.CloseDialog = D
    app.update(); assert app.state() == "normal"
    dialog(None); app.on_close_request(); app.update()
    assert app.state() == "normal" and app.pdata["close_action"] == "ask", "Cancelar no cierra ni recuerda"
    dialog("background"); app.on_close_request(); app.update()
    assert app.state() == "withdrawn" and app._eco and app.tray.exists(), "segundo plano: sin ventana, icono, ahorro"
    pt.user32.SendMessageW(app.tray.hwnd, pt.CALLBACK_MSG, 1, pt.WM_LBUTTONUP)
    assert wait(lambda: app.state() == "normal")
    app.update(); assert not app.tray.exists() and not app._eco, "clic en el icono reabre"
    dialog("background"); app.on_close_request(); app.update()
    assert pt.signal_existing()
    assert wait(lambda: app.state() == "normal"), "una 2.a copia reabre la ventana de la primera"
    dialog("background"); app.on_close_request(); app.update()
    app.tray.handle_command(pt.CMD_OPEN)
    assert wait(lambda: app.state() == "normal"), "menu del icono: Abrir"
    dialog("background", remember=True); app.on_close_request(); app.update()
    assert app.pdata["close_action"] == "background" and app.close_var.get() == "Segundo plano"
    assert pp.load()["close_action"] == "background", "eleccion guardada en disco"
    app.show_window(); app.update()
    def boom(master): raise AssertionError("no debe preguntar si ya se recordo la eleccion")
    ui.CloseDialog = boom
    app.on_close_request(); app.update()
    assert app.state() == "withdrawn", "con la eleccion recordada no pregunta"
    app.show_window(); app.update()
    app.close_var.set("Preguntar"); app.close_pref_changed()
    assert app.pdata["close_action"] == "ask" and pp.load()["close_action"] == "ask", "se cambia desde 'Al cerrar'"
    app.close_var.set("Cerrar"); app.close_pref_changed()
    print("cerrar: preguntar / segundo plano / recordar / icono OK")
    app.on_close_request()                   # 'Cerrar' recordado: sale del todo
    try:
        app.winfo_exists(); raise AssertionError("la app debia cerrarse")
    except tk.TclError:
        pass
    assert pt.signal_existing() is False, "al cerrar del todo desaparece la ventana de la bandeja"
    print("TODO OK")
finally:
    for p in procs: p.kill()
    time.sleep(0.4); cleanup_reg(); shutil.rmtree(tmp, ignore_errors=True)
