import html
import os
import psycopg2
from psycopg2.extras import RealDictCursor
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="InfraMap 2D", page_icon="🗺️", layout="wide")


def get_conn():
  if "DATABASE_URL" in st.secrets and st.secrets["DATABASE_URL"]:
    return psycopg2.connect(str(st.secrets["DATABASE_URL"]).strip())
  if "postgres" in st.secrets:
    pg = dict(st.secrets["postgres"])
    pg.setdefault("sslmode", "require")
    return psycopg2.connect(**pg)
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
    conn.commit()
  finally:
    conn.close()


def carregar_dados():
  conn = get_conn()
  try:
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
      cur.execute("SELECT * FROM estacoes_trabalho ORDER BY id;")
      return [dict(r) for r in cur.fetchall()]
  finally:
    conn.close()


def credenciar_dispositivo(valores):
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
          valores,
      )
    conn.commit()
  finally:
    conn.close()


def cor_status(status):
  cores = {"online": "#16a34a", "alerta": "#d97706", "offline": "#dc2626"}
  return cores.get((status or "").lower(), "#2563eb")


def desenhar_simbolo_svg(tipo, cx, cy, cor, selecionado=False):
  t = (tipo or "PC").lower()
  anel = (
      f'<circle cx="{cx}" cy="{cy}" r="20" fill="none" stroke="#94a3b8"'
      ' stroke-dasharray="3,3" />'
      if selecionado
      else ""
  )

  if t == "notebook":
    pts = f"{cx},{cy-12} {cx+14},{cy} {cx},{cy+12} {cx-14},{cy}"
    return (
        f'{anel}<polygon points="{pts}" fill="{cor}" stroke="#fff"'
        ' stroke-width="1.5" />'
    )
  if t == "switch":
    return (
        f'{anel}<rect x="{cx-16}" y="{cy-8}" width="32" height="16" rx="3"'
        f' fill="{cor}" stroke="#fff" stroke-width="1.5" />'
    )
  if t == "sensor":
    return (
        f'{anel}<circle cx="{cx}" cy="{cy}" r="11" fill="{cor}" stroke="#fff"'
        ' stroke-width="1.5" />'
    )
  return (
      f'{anel}<rect x="{cx-11}" y="{cy-11}" width="22" height="22" rx="3"'
      f' fill="{cor}" stroke="#fff" stroke-width="1.5" />'
  )


try:
  preparar_banco()
  dados = carregar_dados()
except Exception as e:
  st.error(f"Erro ao conectar no banco: {e}")
  st.stop()

# --- Cabeçalho nativo limpo ---
col_titulo, col_perfil = st.columns([4, 1])
col_titulo.title("🗺️ InfraMap 2D — Mapeamento de Ativos de TI")
col_perfil.caption("Perfil: Suporte de TI N1/N2")

aba_mapa, aba_cadastro, aba_resumo = st.tabs(
    ["Planta Baixa & Inspeção", "Credenciamento", "Painel Executivo"]
)

# ==============================================================================
# ABA 1: PLANTA BAIXA & INSPEÇÃO
# ==============================================================================
with aba_mapa:
  f1, f2, k1, k2, k3, k4 = st.columns([1.5, 1.5, 1, 1, 1, 1])
  tipos = ["Todos"] + sorted({d["tipo_dispositivo"] for d in dados})
  filtro_tipo = f1.selectbox("Filtrar por Tipo", tipos)
  filtro_status = f2.selectbox(
      "Filtrar por Condição", ["Todos", "Online", "Alerta", "Offline"]
  )

  filtrados = [
      d
      for d in dados
      if (filtro_tipo == "Todos" or d["tipo_dispositivo"] == filtro_tipo)
      and (filtro_status == "Todos" or d["status_rede"] == filtro_status)
  ]

  k1.metric("Exibidos", len(filtrados))
  k2.metric(
      "Online", sum(1 for d in filtrados if d["status_rede"] == "Online")
  )
  k3.metric(
      "Alerta", sum(1 for d in filtrados if d["status_rede"] == "Alerta")
  )
  k4.metric(
      "Offline", sum(1 for d in filtrados if d["status_rede"] == "Offline")
  )

  selecionado = None
  if filtrados:
    opcoes = [
        f"{d['codigo_mesa']} — {d['tipo_dispositivo']}" for d in filtrados
    ]
    escolha = st.selectbox("Selecionar ativo para inspeção:", opcoes)
    selecionado = filtrados[opcoes.index(escolha)]

  col_planta, col_tabela = st.columns([1.8, 1.2])

  with col_planta:
    with st.container(border=True):
      st.subheader("Planta Baixa 2D — Pavimento 01")
      elementos = ""
      for d in filtrados:
        cx = max(40, min(560, int(d["coordenada_x"] or 120)))
        cy = max(50, min(280, int(d["coordenada_y"] or 150)))
        cor = cor_status(d["status_rede"])
        eh_sel = selecionado is not None and d["id"] == selecionado["id"]
        simbolo = desenhar_simbolo_svg(
            d["tipo_dispositivo"], cx, cy, cor, eh_sel
        )
        nome = html.escape(str(d["codigo_mesa"]))
        elementos += (
            f"{simbolo}"
            f'<text x="{cx}" y="{cy + 23}" text-anchor="middle"'
            ' fill="#e2e8f0" font-size="11"'
            f' font-family="sans-serif">{nome}</text>'
        )

      svg = (
          f'<svg viewBox="0 0 600 310" style="width:100%; height:315px;'
          ' background:#0f172a; border-radius:6px; display:block;">'
          '<rect x="12" y="12" width="576" height="286" fill="none"'
          ' stroke="#475569" stroke-width="2" />'
          '<rect x="12" y="12" width="150" height="145" fill="#1e293b"'
          ' stroke="#475569" stroke-width="1.5" />'
          '<text x="22" y="30" fill="#94a3b8" font-size="10"'
          ' font-weight="bold">SALA DE RACK / TI</text>'
          '<rect x="12" y="175" width="165" height="123" fill="#1e293b"'
          ' fill-opacity="0.5" stroke="#475569" stroke-width="1.5" />'
          '<text x="22" y="193" fill="#94a3b8" font-size="10"'
          ' font-weight="bold">SALA DE REUNIÃO A</text>'
          '<text x="190" y="30" fill="#94a3b8" font-size="10"'
          ' font-weight="bold">ÁREA OPERACIONAL — ESTAÇÕES DE TRABALHO</text>'
          '<rect x="210" y="65" width="145" height="60" fill="none"'
          ' stroke="#334155" stroke-dasharray="4,3" />'
          '<rect x="395" y="65" width="145" height="60" fill="none"'
          ' stroke="#334155" stroke-dasharray="4,3" />'
          '<rect x="210" y="190" width="145" height="60" fill="none"'
          ' stroke="#334155" stroke-dasharray="4,3" />'
          '<rect x="395" y="190" width="145" height="60" fill="none"'
          f' stroke="#334155" stroke-dasharray="4,3" />{elementos}</svg>'
      )
      components.html(svg, height=330)
      st.caption(
          "Formas: Quadrado = PC | Losango = Notebook | Retângulo = Switch |"
          " Círculo = Sensor • Cores: Verde = Online | Amarelo = Alerta |"
          " Vermelho = Offline"
      )

  with col_tabela:
    with st.container(border=True):
      st.subheader("Inventário de Ativos")
      if filtrados:
        tabela = [
            {
                "ID / Mesa": d["codigo_mesa"],
                "Tipo": d["tipo_dispositivo"],
                "IP": d["ip_maquina"],
                "Condição": d["status_rede"],
            }
            for d in filtrados
        ]
        st.dataframe(
            tabela, use_container_width=True, hide_index=True, height=345
        )
      else:
        st.info("Nenhum ativo encontrado.")

  if selecionado:
    with st.container(border=True):
      st.subheader(
          f"Inspeção de Dispositivo — {selecionado['codigo_mesa']}"
          f" ({selecionado['tipo_dispositivo']})"
      )
      c1, c2, c3, c4 = st.columns(4)
      c1.metric(
          "Tipo / Marca",
          f"{selecionado['tipo_dispositivo']} |"
          f" {selecionado['marca_dispositivo']}",
      )
      c2.metric("Responsável / Área", selecionado["responsavel"] or "-")
      c3.metric("Endereço IP", selecionado["ip_maquina"] or "-")
      c4.metric("Condição Atual", selecionado["status_rede"])

      c5, c6, c7 = st.columns(3)
      c5.metric("Monitoramento", selecionado["estado_monitoramento"])
      c6.metric("Monitores", selecionado["monitores_conectados"])
      c7.metric("Conta Office", selecionado["conta_office"])

# ==============================================================================
# ABA 2: CREDENCIAMENTO
# ==============================================================================
with aba_cadastro:
  with st.form("form_cadastro", clear_on_submit=True):
    st.subheader("Cadastrar Novo Dispositivo")
    a1, a2, a3, a4 = st.columns(4)
    mesa = a1.text_input("ID / Mesa*", placeholder="Ex.: MESA-05")
    tipo = a2.selectbox("Tipo", ["PC", "Notebook", "Switch", "Sensor"])
    marca = a3.text_input("Marca", placeholder="Ex.: Dell, Lenovo")
    status = a4.selectbox("Condição", ["Online", "Alerta", "Offline"])

    b1, b2, b3, b4 = st.columns(4)
    resp = b1.text_input("Responsável / Área", placeholder="Ex.: Operações")
    ip = b2.text_input("IP", placeholder="Ex.: 10.10.2.20")
    monit = b3.selectbox("Monitoramento", ["Ativo", "Pendente", "Sem Agente"])
    telas = b4.text_input("Monitores", placeholder="Ex.: 2x Full HD")

    c1, c2, c3 = st.columns(3)
    office = c1.text_input("Conta Office", placeholder="usuario@empresa.com.br")
    cx = c2.number_input("Posição X (40 a 560)", 40, 560, 260, step=10)
    cy = c3.number_input("Posição Y (50 a 280)", 50, 280, 95, step=10)

    if st.form_submit_button("Credenciar Dispositivo"):
      if not mesa.strip():
        st.warning("Informe o ID / Mesa.")
      else:
        credenciar_dispositivo((
            mesa.strip(),
            tipo,
            resp.strip() or "Não atribuído",
            ip.strip() or "Sem IP",
            status,
            monit,
            office.strip() or "Não informada",
            telas.strip() or "1x Monitor",
            marca.strip() or "Genérico",
            int(cx),
            int(cy),
        ))
        st.success(f"Ativo '{mesa.strip()}' cadastrado!")
        st.rerun()

# ==============================================================================
# ABA 3: PAINEL EXECUTIVO
# ==============================================================================
with aba_resumo:
  total = len(dados)
  online = sum(1 for d in dados if d["status_rede"] == "Online")
  taxa = (online / total * 100) if total else 0.0

  r1, r2, r3 = st.columns(3)
  r1.metric("Total de Ativos", total)
  r2.metric("Disponibilidade", f"{taxa:.1f}%")
  r3.metric(
      "Monitoramento Pendente",
      sum(1 for d in dados if d["estado_monitoramento"] != "Ativo"),
  )
