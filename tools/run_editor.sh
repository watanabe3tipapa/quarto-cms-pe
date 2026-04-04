#!/bin/bash
cd "$(dirname "$0")/lexical_frontend" && npm install && npm run build && cd ../.. && uv sync && .venv/bin/streamlit run tools/streamlit_editor.py
