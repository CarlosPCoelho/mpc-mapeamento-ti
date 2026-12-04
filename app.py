import html
import os
import psycopg2
from psycopg2.extras import RealDictCursor
import streamlit as st

st.set_page_config(
    page_title="Mapeamento de TI", page_icon="🗺️", layout="wide"
)

st.title("🗺️ Mapeamento 2D de Dispositivos e Credenciamento")
st.write(
    "Inventário técnico, monitoramento, periféricos e cadastro direto no"
    " PostgreSQL."
)


def get_conn():
  # 1. Streamlit Secrets: DATABASE_URL
  try:
    if "DATABASE_URL" in st.secrets and st.secrets["DATABASE_URL"]:
      return psycopg2.connect(str(st.secrets["DATABASE_URL"]).strip())
  except Exception:
    pass

  # 2. Streamlit Secrets: seção [postgres]
  try:
    if "postgres" in st.secrets:
      pg = dict(st.secrets["postgres"])
      if "sslmode" not in pg and "localhost" not in str(pg.get("host", "")):
        pg["sslmode"] = "require"
      return psycopg2.connect(**pg)
  except Exception:
    pass

  # 3. Variável de ambiente DATABASE_URL
  if os.getenv("DATABASE_URL"):
    return psycopg2.connect(os.getenv("DATABASE_URL").strip())

  # 4. Fallback local
  return psycopg2.connect(
      host=os.getenv("DB_HOST", "localhost"),
      port=int(os.getenv("DB_PORT", "5432")),
      dbname=os.getenv("DB_NAME", "mpc_db"),
      user=os.getenv("DB_USER", "postgres"),
      password=os.getenv("DB_PASSWORD", "SUA_SENHA"),
  )


def preparar_banco():
  conn = get_conn()
  try:
    with conn.cursor() as cur:
      cur.execute("""
                CREATE TABLE IF NOT EXISTS estacoes_trabalho (
                    id SERIAL PRIMARY KEY,
                    codigo_mesa VARCHAR(50) NOT NULL,
                    tipo_dispositivo VARCHAR(30) DEFAULT 'PC',
                    responsavel VARCHAR(100),
                    ip_maquina VARCHAR(50),
                    status_rede VARCHAR(20),
                    estado_monitoramento VARCHAR(40) DEFAULT 'Ativo',
                    conta_office VARCHAR(120) DEFAULT 'Não informada',
                    monitores_conectados VARCHAR(60) DEFAULT '1x Monitor',
                    marca_dispositivo VARCHAR(60) DEFAULT 'Genérico',
                    coordenada_x INT,
                    coordenada_y INT
                );
            """)
      cur.execute("""
                ALTER TABLE estacoes_trabalho
                ADD COLUMN IF NOT EXISTS tipo_dispositivo VARCHAR(30) DEFAULT 'PC',
                ADD COLUMN IF NOT EXISTS estado_monitoramento VARCHAR(40) DEFAULT 'Ativo',
                ADD COLUMN IF NOT EXISTS conta_office VARCHAR(120) DEFAULT 'Não informada',
                ADD COLUMN IF NOT EXISTS monitores_conectados VARCHAR(60) DEFAULT '1x Monitor',
                ADD COLUMN IF NOT EXISTS marca_dispositivo VARCHAR(60) DEFAULT 'Genérico';
            """)
    conn.commit()
  finally:
    conn.close()


def carregar_dados():
  conn = get_conn()
  try:
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
      cur.execute("""
                SELECT
                    id,
                    codigo_mesa,
                    COALESCE(tipo_dispositivo, 'PC') AS tipo_dispositivo,
                    responsavel,
                    ip_maquina,
                    status_rede,
                    COALESCE(estado_monitoramento, 'Ativo') AS estado_monitoramento,
                    COALESCE(conta_office, 'Não informada') AS conta_office,
                    COALESCE(monitores_conectados, '1x Monitor') AS monitores_conectados,
                    COALESCE(marca_dispositivo, 'Genérico') AS marca_dispositivo,
                    coordenada_x,
                    coordenada_y
                FROM estacoes_trabalho
                ORDER BY id;
            """)
      rows = cur.fetchall()
    return [dict(r) for r in rows]
  finally:
    conn.close()


def credenciar_dispositivo(
    codigo_mesa,
    tipo_dispositivo,
    responsavel,
    ip_maquina,
    status_rede,
    estado_monitoramento,
    conta_office,
    monitores_conectados,
    marca_dispositivo,
    x,
    y,
):
  conn = get_conn()
  try:
    with conn.cursor() as cur:
      cur.execute(
          """
                INSERT INTO estacoes_trabalho
                    (codigo_mesa, tipo_dispositivo, responsavel, ip_maquina, status_rede,
                     estado_monitoramento, conta_office, monitores_conectados, marca_dispositivo,
                     coordenada_x, coordenada_y)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
            """,
          (
              codigo_mesa,
              tipo_dispositivo,
              responsavel,
              ip_maquina,
              status_rede,
              estado_monitoramento,
              conta_office,
              monitores_conectados,
              marca_dispositivo,
              x,
              y,
          ),
      )
    conn.commit()
  finally:
    conn.close()


def cor_status(status):
  s = (status or "").lower()
  if s == "online":
    return "#16a34a"
  if s == "offline":
    return "#dc2626"
  if s == "alerta":
    return "#d97706"
  return "#2563eb"


def desenhar_simbolo_svg(tipo, cx, cy, cor):
  t = (tipo or "PC").lower()
  if t == "notebook":
    pts = f"{cx},{cy-14} {cx+16},{cy} {cx},{cy+14} {cx-16},{cy}"
    return f'<polygon points="{pts}" fill="{cor}" stroke="#ffffff" stroke-width="2" />'
  if t == "switch":
    return (
        f'<rect x="{cx-18}" y="{cy-10}" width="36" height="20" rx="4"'
        f' fill="{cor}" stroke="#ffffff" stroke-width="2" />'
    )
  if t == "sensor":
    return (
        f'<circle cx="{cx}" cy="{cy}" r="13" fill="{cor}" stroke="#ffffff"'
        f' stroke-width="2" />'
        f'<circle cx="{cx}" cy="{cy}" r="5" fill="#111827" />'
    )
  return (
      f'<rect x="{cx-13}" y="{cy-13}" width="26" height="26" rx="3"'
      f' fill="{cor}" stroke="#ffffff" stroke-width="2" />'
  )


try:
  preparar_banco()
  dados = carregar_dados()
except Exception as e:
  st.error(f"Erro ao conectar/atualizar o banco: {e}")
  st.stop()

# Credenciamento de novo dispositivo 
with st.expander("➕ Credenciar Novo Dispositivo no Mapa", expanded=False):
  with st.form("form_credenciamento", clear_on_submit=True):
    f1, f2, f3, f4 = st.columns(4)
    codigo_mesa = f1.text_input(
        "Identificação / Mesa*", placeholder="Ex.: Mesa-07"
    )
    tipo_dispositivo = f2.selectbox(
        "Tipo de Dispositivo", ["PC", "Notebook", "Switch", "Sensor"]
    )
    marca_dispositivo = f3.text_input(
        "Marca do Dispositivo", placeholder="Ex.: Dell, Lenovo, HP"
    )
    status_rede = f4.selectbox("Condição Atual", ["Online", "Alerta", "Offline"])

    f5, f6, f7, f8 = st.columns(4)
    responsavel = f5.text_input(
        "Responsável / Área", placeholder="Ex.: Ana Paula / Fiscal"
    )
    ip_maquina = f6.text_input("Endereço IP", placeholder="Ex.: 192.168.1.40")
    estado_monitoramento = f7.selectbox(
        "Estado do Monitoramento", ["Ativo", "Pendente", "Sem Agente"]
    )
    monitores_conectados = f8.text_input(
        "Monitores Conectados", placeholder="Ex.: 2x Full HD"
    )

    f9, f10, f11 = st.columns(3)
    conta_office = f9.text_input(
        "Conta Office (Ativação)", placeholder="Ex.: usuario@escritorio.com.br"
    )
    coord_x = f10.number_input(
        "Posição X (40 a 560)", min_value=40, max_value=560, value=280, step=10
    )
    coord_y = f11.number_input(
        "Posição Y (50 a 280)", min_value=50, max_value=280, value=170, step=10
    )

    enviado = st.form_submit_button("Credenciar Dispositivo")
    if enviado:
      if not codigo_mesa.strip():
        st.warning("Informe a identificação/mesa do dispositivo.")
      else:
        try:
          credenciar_dispositivo(
              codigo_mesa.strip(),
              tipo_dispositivo,
              responsavel.strip() or "Não atribuído",
              ip_maquina.strip() or "Sem IP",
              status_rede,
              estado_monitoramento,
              conta_office.strip() or "Não informada",
              monitores_conectados.strip() or "1x Monitor",
              marca_dispositivo.strip() or "Genérico",
              int(coord_x),
              int(coord_y),
          )
          st.success(f"Dispositivo '{codigo_mesa.strip()}' credenciado!")
          st.rerun()
        except Exception as e:
          st.error(f"Erro ao credenciar: {e}")

# Filtros 
col_filtro1, col_filtro2 = st.columns(2)
tipos_disponiveis = ["Todos"] + sorted(
    list({d["tipo_dispositivo"] for d in dados})
)
filtro_tipo = col_filtro1.selectbox(
    "Filtrar por Tipo de Dispositivo", tipos_disponiveis
)
filtro_status = col_filtro2.selectbox(
    "Filtrar por Condição Atual", ["Todos", "Online", "Alerta", "Offline"]
)

dados_filtrados = dados
if filtro_tipo != "Todos":
  dados_filtrados = [
      d for d in dados_filtrados if d["tipo_dispositivo"] == filtro_tipo
  ]
if filtro_status != "Todos":
  dados_filtrados = [
      d for d in dados_filtrados if d["status_rede"] == filtro_status
  ]

# Métricas 
m1, m2, m3, m4 = st.columns(4)
m1.metric("Exibidos no Mapa", len(dados_filtrados))
m2.metric(
    "Online", sum(1 for d in dados_filtrados if d["status_rede"] == "Online")
)
m3.metric(
    "Alerta", sum(1 for d in dados_filtrados if d["status_rede"] == "Alerta")
)
m4.metric(
    "Offline", sum(1 for d in dados_filtrados if d["status_rede"] == "Offline")
)

# Mapa 2D + Tabela 
col_mapa, col_lista = st.columns([1.85, 1.15])

with col_mapa:
  st.subheader("Planta Baixa 2D por Tipo e Condição")
  if dados_filtrados:
    elementos_svg = ""
    for i, d in enumerate(dados_filtrados):
      cx = max(45, min(555, int(d["coordenada_x"] or 100)))
      cy = max(60, min(275, int(d["coordenada_y"] or 150)))
      cor = cor_status(d["status_rede"])
      simbolo = desenhar_simbolo_svg(d["tipo_dispositivo"], cx, cy, cor)
      rotulo = html.escape(f"{d['codigo_mesa']} ({d['tipo_dispositivo']})")
      
      dy_texto = -18 if i % 2 == 0 else -30
      elementos_svg += (
          f"{simbolo}"
          f'<text x="{cx}" y="{cy + dy_texto}" text-anchor="middle"'
          ' fill="#e5e7eb" font-size="11"'
          f' font-family="sans-serif">{rotulo}</text>'
      )

    svg_html = (
        '<div style="border:1px solid #374151; border-radius:8px;'
        ' padding:8px; background:#0b111a;">'
        '  <svg viewBox="0 0 600 320" style="width:100%; height:330px;'
        ' display:block;">'
        '    <rect x="10" y="10" width="580" height="300" fill="none"'
        ' stroke="#4b5563" stroke-dasharray="6,4" />'
        '    <text x="24" y="30" fill="#9ca3af" font-size="12"'
        ' font-family="sans-serif">Planta Baixa (2D) — Formas: Tipo | Cores:'
        " Condição Atual</text>"
        f"    {elementos_svg}"
        "  </svg>"
        "</div>"
    )
    st.markdown(svg_html, unsafe_allow_html=True)
    st.caption(
        "Formas: Quadrado = PC | Losango = Notebook | Retângulo = Switch |"
        " Círculo = Sensor. Cores: Verde = Online | Amarelo = Alerta | Vermelho"
        " = Offline."
    )
  else:
    st.info("Nenhum dispositivo corresponde aos filtros selecionados.")

with col_lista:
  st.subheader("Inventário Filtrado")
  if dados_filtrados:
    linhas = ""
    for d in dados_filtrados:
      cor = cor_status(d["status_rede"])
      linhas += (
          "<tr style='border-bottom:1px solid #262b36;'>"
          f"<td style='padding:6px 5px; white-space:nowrap;'>{html.escape(str(d['codigo_mesa']))}</td>"
          f"<td style='padding:6px 5px; white-space:nowrap;'>{html.escape(str(d['tipo_dispositivo']))}</td>"
          f"<td style='padding:6px 5px; white-space:nowrap;'>{html.escape(str(d['marca_dispositivo']))}</td>"
          f"<td style='padding:6px 5px; white-space:nowrap;'><span style='color:{cor};font-weight:bold;'>● {html.escape(str(d['status_rede']))}</span></td>"
          "</tr>"
      )
    st.markdown(
        f"""
        <div style="overflow-x:auto;">
            <table style="width:100%; border-collapse:collapse; font-size:0.85rem;">
                <thead>
                    <tr style="border-bottom:2px solid #444; text-align:left;">
                        <th style="padding:6px 5px;">Mesa</th>
                        <th style="padding:6px 5px;">Tipo</th>
                        <th style="padding:6px 5px;">Marca</th>
                        <th style="padding:6px 5px;">Condição</th>
                    </tr>
                </thead>
                <tbody>{linhas}</tbody>
            </table>
        </div>
        """,
        unsafe_allow_html=True,
    )
  else:
    st.info("Sem registros para exibir.")

#  Inspeção
st.divider()
st.subheader("Inspeção Completa do Dispositivo")
if dados:
  opcoes = [
      f"{d['codigo_mesa']} — {d['tipo_dispositivo']} (ID {d['id']})"
      for d in dados
  ]
  escolhido = st.selectbox("Selecione um dispositivo para inspecionar:", opcoes)
  idx = opcoes.index(escolhido)
  det = dados[idx]

  i1, i2, i3, i4 = st.columns(4)
  i1.metric(
      "Tipo / Marca", f"{det['tipo_dispositivo']} | {det['marca_dispositivo']}"
  )
  i2.metric("Responsável / Área", det["responsavel"] or "Não atribuído")
  i3.metric("IP da Máquina", det["ip_maquina"] or "Sem IP")
  i4.metric("Condição de Rede", det["status_rede"])

  d1, d2, d3 = st.columns(3)
  d1.metric("Estado do Monitoramento", det["estado_monitoramento"])
  d2.metric("Monitores Conectados", det["monitores_conectados"])
  d3.metric("Conta Office", det["conta_office"])
else:
  st.warning(
      "Nenhuma estação cadastrada ainda. Use o painel acima para credenciar a"
      " primeira!"
  )
