#!/bin/bash

cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 is required but was not found."
  echo "Install Python 3 and try again."
  read -r -p "Press Enter to close..."
  exit 1
fi

python3 -m pip install -r requirements.txt
python3 -m streamlit run app/app.py
