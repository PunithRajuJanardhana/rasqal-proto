"""Simple script to add ModuleContent to the database.
Usage:
  python scripts/add_module_content.py --module 1 --title "Intro" --text "Long content here..."
Or read from a file:
  python scripts/add_module_content.py --module 1 --title "Intro" --file content.md
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import argparse
from sqlmodel import Session, select
from app.models import ModuleContent
from app.db import engine

parser = argparse.ArgumentParser()
parser.add_argument("--module", type=int, required=True, help="Module ID to attach content to")
parser.add_argument("--title", type=str, default=None)
parser.add_argument("--text", type=str, default=None)
parser.add_argument("--file", type=str, default=None)
args = parser.parse_args()

if not args.text and not args.file:
    raise SystemExit("Provide either --text or --file with content to insert.")

content_text = args.text
if args.file:
    with open(args.file, "r", encoding="utf-8") as f:
        content_text = f.read()

with Session(engine) as session:
    mc = ModuleContent(module_id=args.module, title=args.title, content_text=content_text)
    session.add(mc)
    session.commit()
    print(f"Inserted ModuleContent id={mc.id} for module={args.module}")
