# Mapeamento 2D de Infraestrutura e Ativos de TI

Protótipo funcional desenvolvido para a disciplina de Engenharia de Software (UFRN), para inventário técnico, credenciamento de dispositivos e visualização em mapa 2D com PostgreSQL.

## Link do App
- Streamlit Cloud: `https://mpc-mapeamento-ti-tmsejmpereinrvdcdmlhvp.streamlit.app/#planta-baixa-2-d-por-tipo-e-condicao`

## O que o sistema faz
- Desenha um mapa 2D (SVG) com formas por tipo (`PC`, `Notebook`, `Switch`, `Sensor`) e cores por status (`Online`, `Alerta`, `Offline`).
- Permite cadastrar novos dispositivos salvando direto no banco PostgreSQL (Neon).
- Filtra os equipamentos, mostra contadores e exibe os detalhes de cada item selecionado.

## Como rodar local
1. Instale as dependências: `pip install -r requirements.txt`
2. Crie `.streamlit/secrets.toml` com a sua `DATABASE_URL` do Neon.
3. Rode: `streamlit run app.py`
