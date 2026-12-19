import streamlit as st
import random
import time
from collections import Counter
import pandas as pd

st.set_page_config(page_title="SortLine Pro | Clasificadora automática", page_icon="🏭", layout="wide")

# -------------------- Estado --------------------
DEFAULTS = {
    "running": False, "speed": 1.0, "spawn_acc": 0.0, "items": [],
    "total": 0, "counts": {"Pequeño": 0, "Mediano": 0, "Grande": 0},
    "history": [], "last_event": "Sistema listo", "cycle": 0,
    "gate_open": False, "active_piston": None, "active_gate": None, "last_tick": time.time()
}
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v.copy() if isinstance(v, (dict, list)) else v

def reset_sim():
    for k, v in DEFAULTS.items():
        st.session_state[k] = v.copy() if isinstance(v, (dict, list)) else v

def classify(height):
    if height < 15:
        return "Pequeño"
    if height < 25:
        return "Mediano"
    return "Grande"

def color_for(kind):
    return {"Pequeño": "#38bdf8", "Mediano": "#f59e0b", "Grande": "#a78bfa"}[kind]

# -------------------- Estilos --------------------
st.markdown("""
<style>
.block-container {padding-top: 1.2rem; padding-bottom: 2rem;}
.metric-card {background:linear-gradient(135deg,#14283f,#203c59);padding:16px;border-radius:14px;color:white;border:1px solid #35536f}
.metric-label {font-size:13px;color:#c5d7e8}.metric-value {font-size:30px;font-weight:800}
.machine {position:relative;height:300px;background:linear-gradient(#edf4f8,#d9e6ee);border:2px solid #91a9b9;border-radius:18px;overflow:hidden}
.machine-title {position:absolute;top:12px;left:18px;font-weight:800;color:#29465c}
.belt {position:absolute;left:4%;right:4%;top:190px;height:42px;background:repeating-linear-gradient(90deg,#263746 0 24px,#536879 24px 38px);border:5px solid #8da1ae;border-radius:8px;animation:beltmove .55s linear infinite}
.belt.stopped {animation-play-state:paused}
.roller {position:absolute;top:224px;width:28px;height:28px;background:#536879;border-radius:50%;border:4px solid #243746}
.obj {position:absolute;top:142px;width:42px;height:42px;border-radius:7px 7px 3px 3px;border:2px solid #20394d;box-shadow:0 4px 6px #0003;transform:translateX(-50%);display:flex;align-items:center;justify-content:center;color:#102030;font-size:11px;font-weight:900}
.sensor {position:absolute;top:74px;width:8px;height:54px;background:#334e62;border-radius:4px}
.sensor:after {content:'';position:absolute;top:50px;left:-7px;width:22px;height:7px;background:#64748b;border-radius:4px}
.sensor.active:after {background:#22c55e;box-shadow:0 0 12px #22c55e,0 0 22px #22c55e}
.sensor-label {position:absolute;top:55px;font-size:11px;color:#29465c;font-weight:700;transform:translateX(-50%)}
.piston {position:absolute;top:113px;width:16px;height:58px;background:#78909f;border:2px solid #344e60;border-radius:4px;transform:translateX(-50%)}
.piston:after {content:'';position:absolute;bottom:-27px;left:4px;width:5px;height:28px;background:#d4e0e7;border:1px solid #607d8b}
.piston.active {animation:push .65s ease-in-out;background:#22c55e;box-shadow:0 0 14px #22c55e}
.gate-arm {position:absolute;top:185px;width:44px;height:9px;background:#64748b;border:2px solid #263746;border-radius:6px;transform:translateX(-22px) rotate(0deg);transform-origin:4px 50%;z-index:6;transition:transform .35s ease,background .25s ease,box-shadow .25s ease}
.gate-arm.active {background:#22c55e;box-shadow:0 0 15px #22c55e;transform:translateX(-22px) rotate(90deg)}
.chute {position:absolute;top:228px;width:9%;height:38px;background:linear-gradient(#dce8ee,#b9cbd5);border:3px solid #78909f;border-top:0;border-radius:0 0 10px 10px;opacity:.95;box-shadow:inset 0 4px 7px #78909f55}
.chute:before {content:"";position:absolute;top:-8px;left:8%;right:8%;height:7px;background:#78909f;border-radius:4px}
.sensor-beam {position:absolute;top:124px;height:58px;border-left:2px dashed #ef4444;opacity:.75}
.obj.ejecting {transition:left .7s ease,top .7s ease;z-index:5;box-shadow:0 0 14px #f97316}
.obj.ejecting {z-index:5;box-shadow:0 0 14px #f97316}
@keyframes push {0%,100%{transform:translateX(-50%) translateY(0)}45%,65%{transform:translateX(-50%) translateY(28px)}}
@keyframes beltmove {to{background-position:38px 0}}
.status-light {display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:7px;background:#64748b}
.status-light.on {background:#22c55e;box-shadow:0 0 10px #22c55e}
.legend-dot {display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px}
.small-note {color:#617789;font-size:12px}
</style>
""", unsafe_allow_html=True)

st.title("🏭 SortLine Pro")
st.caption("Faja transportadora con tres sensores fotoeléctricos y compuertas redireccionadoras · Simulador didáctico")

with st.sidebar:
    st.header("⚙️ Panel de control")
    st.session_state.speed = st.slider("Velocidad del motor", 0.25, 2.5, float(st.session_state.speed), 0.25, help="A mayor velocidad, los objetos avanzan más rápido.")
    spawn_rate = st.slider("Frecuencia de ingreso (objetos/min)", 6, 60, 24, 3)
    st.markdown("**Umbrales de los sensores fotoeléctricos**")
    s1_limit = st.number_input("S1 · Umbral inferior (cm)", min_value=1, max_value=100, value=15, step=1)
    s2_limit = st.number_input("S2 · Umbral intermedio (cm)", min_value=2, max_value=120, value=20, step=1)
    s3_limit = st.number_input("S3 · Umbral superior (cm)", min_value=3, max_value=150, value=25, step=1)
    valid_thresholds = s1_limit < s2_limit < s3_limit
    if not valid_thresholds:
        st.error("Orden requerido: S1 < S2 < S3. Ajusta los umbrales para continuar.")
    else:
        st.caption(f"S1 ≥ {s1_limit} cm  ·  S2 ≥ {s2_limit} cm  ·  S3 ≥ {s3_limit} cm")
    st.divider()
    a, b = st.columns(2)
    if a.button("▶ Iniciar", use_container_width=True, type="primary"):
        st.session_state.running = True
        st.session_state.last_tick = time.time()
    if b.button("⏸ Detener", use_container_width=True):
        st.session_state.running = False
    if st.button("↻ Reiniciar estadísticas", use_container_width=True):
        reset_sim()
        st.rerun()
    st.caption("La simulación representa el comportamiento lógico del sistema. No controla hardware real.")

# Header metrics
m1, m2, m3, m4 = st.columns(4)
for col, label, val in [
    (m1, "Objetos procesados", st.session_state.total),
    (m2, "Pequeños", st.session_state.counts["Pequeño"]),
    (m3, "Medianos", st.session_state.counts["Mediano"]),
    (m4, "Grandes", st.session_state.counts["Grande"])
]:
    col.markdown(f'<div class="metric-card"><div class="metric-label">{label}</div><div class="metric-value">{val}</div></div>', unsafe_allow_html=True)

st.subheader("1. Simulación de la estación")
status = "🟢 SISTEMA EN MARCHA" if st.session_state.running else "🔴 SISTEMA DETENIDO"
st.markdown(f"**Estado:** {status} &nbsp; · &nbsp; **Motor:** {st.session_state.speed:.2f}× &nbsp; · &nbsp; **Último evento:** {st.session_state.last_event}")

sim_placeholder = st.empty()

@st.fragment(run_every="200ms")
def live_simulation():
    now = time.time()
    dt = min(now - st.session_state.last_tick, 0.5)
    st.session_state.last_tick = now

    if st.session_state.running and valid_thresholds:
        # Introducción de objetos de acuerdo con la frecuencia y la velocidad.
        st.session_state.spawn_acc += dt * (spawn_rate / 60) * st.session_state.speed
        while st.session_state.spawn_acc >= 1:
            h = random.randint(8, 38)
            sensor_count = sum(h >= threshold for threshold in (s1_limit, s2_limit, s3_limit))
            kind = "Pequeño" if sensor_count <= 1 else ("Mediano" if sensor_count == 2 else "Grande")
            st.session_state["items"].append({"id": st.session_state.cycle, "x": 5.0, "h": h, "kind": kind, "sensor_count": sensor_count, "ejecting": False, "eject_t": 0.0, "eject_offset": 0.0})
            st.session_state.cycle += 1
            st.session_state.spawn_acc -= 1

        gate_x = {"Pequeño": 55, "Mediano": 70, "Grande": 85}
        finished = []
        for item in st.session_state["items"]:
            if item.get("ejecting", False):
                item["eject_t"] += dt
                item["eject_offset"] = min(1.0, item["eject_t"] / 0.85)
                if item["eject_t"] >= 0.85:
                    finished.append(item)
            else:
                item["x"] += dt * 22 * st.session_state.speed
                # Cada objeto activa los sensores cuya altura umbral alcanza.
                item["sensor_count"] = sum(item["h"] >= threshold for threshold in (s1_limit, s2_limit, s3_limit))
                item["kind"] = "Pequeño" if item["sensor_count"] <= 1 else ("Mediano" if item["sensor_count"] == 2 else "Grande")
                kind = item["kind"]
                if item["x"] >= gate_x[kind]:
                    item["ejecting"] = True
                    item["eject_t"] = 0.0
                    item["eject_offset"] = 0.0
                    st.session_state.active_gate = kind
                    st.session_state.active_piston = None
                    st.session_state.gate_open = True
                    st.session_state.last_event = f"Compuerta {kind.lower()} desviando objeto {item['id'] + 1}"

        for item in finished:
            kind = item["kind"]
            st.session_state.total += 1
            st.session_state.counts[kind] += 1
            st.session_state.history.append({"N.º": item["id"] + 1, "Altura (cm)": item["h"], "Clasificación": kind, "Hora": time.strftime("%H:%M:%S")})
            st.session_state.last_event = f"Objeto {item['id'] + 1}: {kind.lower()} expulsado ({item['h']} cm)"
        st.session_state["items"] = [x for x in st.session_state["items"] if x not in finished]
        if not any(x.get("ejecting", False) for x in st.session_state["items"]):
            st.session_state.active_piston = None
            st.session_state.active_gate = None
            st.session_state.gate_open = False

    # Dibujo de la estación y objetos que están en tránsito.
    objs = ""
    for item in st.session_state["items"]:
        kind = item.get("kind", "Pequeño")
        height_px = max(24, min(55, item["h"] * 1.35))
        eject = item.get("ejecting", False)
        offset = item.get("eject_offset", 0.0)
        top = (190-height_px) + (65 * offset if eject else 0)
        exit_x = {"Pequeño": 55, "Mediano": 70, "Grande": 85}.get(kind, item["x"])
        left = item["x"] + ((exit_x - item["x"]) * offset if eject else 0)
        eject_class = " ejecting" if eject else ""
        objs += f'<div class="obj{eject_class}" style="left:{left}%;height:{height_px}px;top:{top}px;background:{color_for(kind)}">{item["h"]}cm</div>' 
    belt_class = "" if st.session_state.running else "stopped"
    gate_positions = {"Pequeño": 55, "Mediano": 70, "Grande": 85}
    gates = ""
    for kind, x in gate_positions.items():
        active = "active" if st.session_state.active_gate == kind else ""
        gates += f'<div class="gate-arm {active}" style="left:{x}%"></div>'
    sensor_positions = [22, 31, 40]
    sensor_thresholds = [s1_limit, s2_limit, s3_limit]
    sensor_html = ""
    for idx, (pos, threshold) in enumerate(zip(sensor_positions, sensor_thresholds)):
        detected = any(not x.get("ejecting", False) and abs(x["x"] - pos) <= 2.5 and x["h"] >= threshold for x in st.session_state["items"])
        sensor_html += f'<div class="sensor-label" style="left:{pos}%">S{idx+1} · ≥{threshold} cm</div><div class="sensor {"active" if detected else ""}" style="left:{pos}%"></div><div class="sensor-beam" style="left:{pos}%"></div>'
    html = f"""
    <div class="machine">
      <div class="machine-title">VISTA SUPERIOR / LATERAL DE LA FAJA</div>
      {sensor_html}
      {gates}
      <div class="belt {belt_class}"></div>
      <div class="roller" style="left:4%"></div><div class="roller" style="right:4%"></div>
      {objs}
      <div class="chute" style="left:50.5%"></div><div class="chute" style="left:65.5%"></div><div class="chute" style="left:80.5%"></div>
      <div style="position:absolute;right:2%;bottom:12px;font-size:11px;color:#29465c;font-weight:700">SALIDAS DE CLASIFICACIÓN</div>
      <div style="position:absolute;left:3%;bottom:12px;font-size:11px;color:#29465c;font-weight:700">ALIMENTACIÓN</div>
    </div>
    """
    sim_placeholder.markdown(html, unsafe_allow_html=True)

live_simulation()

st.subheader("2. Indicadores de sensores y actuadores")
c1, c2, c3, c4 = st.columns(4)
sensor_on = [any(not x.get("ejecting", False) and abs(x["x"] - pos) <= 2.5 and x["h"] >= threshold for x in st.session_state["items"]) for pos, threshold in zip((22, 31, 40), (s1_limit, s2_limit, s3_limit))]
for col, name, on in [
    (c1, "Sensor fotoeléctrico S1", sensor_on[0]),
    (c2, "Sensor fotoeléctrico S2", sensor_on[1]),
    (c3, "Sensor fotoeléctrico S3", sensor_on[2]),
    (c4, "Compuertas redireccionadoras", st.session_state.gate_open)
]:
    col.markdown(f'<div class="metric-card"><span class="status-light {"on" if on else ""}"></span>{name}<br><b>{"ACTIVO" if on else "EN ESPERA"}</b></div>', unsafe_allow_html=True)

p1, p2, p3 = st.columns(3)
for col, kind in [(p1, "Pequeño"), (p2, "Mediano"), (p3, "Grande")]:
    active = st.session_state.active_gate == kind
    col.markdown(f'<div class="metric-card"><span class="status-light {"on" if active else ""}"></span>Compuerta {kind}<br><b>{"ABIERTA / DESVIANDO" if active else "EN ESPERA"}</b></div>', unsafe_allow_html=True)

st.subheader("3. Panel de monitoreo y estadísticas")
total = st.session_state.total
if total:
    df = pd.DataFrame([{"Tamaño": k, "Cantidad": v} for k, v in st.session_state.counts.items()])
    left, right = st.columns(2)
    with left:
        st.markdown("**Cantidad por categoría**")
        st.bar_chart(df.set_index("Tamaño"))
    with right:
        st.markdown("**Porcentaje de producción**")
        pct = pd.DataFrame({"Porcentaje": {k: (v / total) * 100 for k, v in st.session_state.counts.items()}})
        st.bar_chart(pct)
else:
    st.info("Aún no hay objetos procesados. Presiona «Iniciar» para comenzar la simulación.")

st.subheader("4. Historial de clasificación")
if st.session_state.history:
    hist = pd.DataFrame(st.session_state.history[::-1])
    st.dataframe(hist, use_container_width=True, hide_index=True)
    st.download_button("⬇ Descargar historial CSV", hist.to_csv(index=False).encode("utf-8-sig"), "historial_sortline.csv", "text/csv")
else:
    st.caption("El historial aparecerá aquí cuando los objetos lleguen al punto de clasificación.")

with st.expander("5. Secuencia de funcionamiento"):
    st.markdown("""
    1. El motor mueve la faja y los objetos ingresan a la estación.
    2. Los sensores fotoeléctricos detectan la altura del objeto.
    3. El controlador determina la categoría según los límites configurados.
    4. Según la cantidad de sensores activados, se determina el tamaño: pequeño (1 o menos), mediano (2) o grande (3).
    5. La compuerta correspondiente gira como una puerta, bloquea el avance recto y guía el objeto hacia la caja alineada con esa salida; después vuelve a su posición abierta.
    6. El sistema actualiza los contadores y el historial de producción.
    """)

st.caption("SortLine Pro · Los umbrales son configurables: S1 < S2 < S3. La simulación es educativa. Para una instalación real se requieren PLC, sensores, protecciones eléctricas y actuadores dimensionados.")
