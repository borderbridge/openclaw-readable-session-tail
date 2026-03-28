#!/usr/bin/env python3
"""
Session JSONL Tailer - All events visible, proper tool call handling
Usage: ./session-tail.py [session-file]
"""

import json
import sys
import os
import time
import re
from datetime import datetime
from pathlib import Path

# Colors
C_USER = '\033[93m'       # Yellow
C_AST = '\033[96m'        # Cyan  
C_TOOL = '\033[1;92m'     # Bold Green (tool name)
C_TOOL_DETAIL = '\033[92m' # Green (args)
C_THINK = '\033[94m'      # Blue
C_RESULT = '\033[90m'     # Gray
C_SYSTEM = '\033[95m'     # Magenta
C_RAW = '\033[37m'        # White
C_RST = '\033[0m'
C_DIM = '\033[2m'

sys.stdout = os.fdopen(sys.stdout.fileno(), 'w', 1)

def get_latest_session():
    session_dirs = [
        Path.home() / ".openclaw" / "agents" / "main" / "sessions",
        Path("/home/glitch/.openclaw/agents/main/sessions"),
    ]
    for session_dir in session_dirs:
        if session_dir.exists():
            jsonls = [p for p in session_dir.glob("*.jsonl") if not p.name.endswith('.tmp') and 'reset' not in p.name and p.stat().st_size > 100]
            if jsonls:
                return max(jsonls, key=lambda p: p.stat().st_mtime)
    return None

def fmt_time(ts):
    if not ts or ts == 'unknown': return '??:??'
    try:
        if isinstance(ts, (int, float)):
            if ts > 1000000000000:
                dt = datetime.fromtimestamp(ts / 1000)
            else:
                dt = datetime.fromtimestamp(ts)
            return dt.strftime("%H:%M:%S")
        dt = datetime.fromisoformat(str(ts).replace('Z', '+00:00'))
        return dt.strftime("%H:%M:%S")
    except:
        return str(ts)[:8]

def calc_indent(ts, label):
    return len(ts) + 3 + len(label) + 1

def strip_timestamp_json(text):
    """Remove the JSON timestamp block but keep header text"""
    pattern = r'(Conversation info \(untrusted metadata\):)\s*```json\s*\{[\s\S]*?\}\s*```'
    return re.sub(pattern, r'\1', text)

def print_multiline(color, ts, label, text):
    if not text:
        return
    text = strip_timestamp_json(text)
    lines = text.split('\n')
    indent = ' ' * calc_indent(ts, label)
    
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        if i == 0:
            print(f"{color}[{ts}] {label} {line}{C_RST}", flush=True)
        else:
            print(f"{color}{indent}{line}{C_RST}", flush=True)

def print_tool_call(ts, name, args):
    """Print full tool call"""
    args_json = json.dumps(args, indent=2, ensure_ascii=False)
    if len(args_json) > 500:
        args_json = args_json[:497] + '...'
    
    print(f"{C_TOOL}[{ts}] → {name}{C_RST}", flush=True)
    indent = "    "
    for line in args_json.split('\n'):
        print(f"{C_TOOL_DETAIL}{indent}{line}{C_RST}", flush=True)

def print_compact(entry):
    msg_type = entry.get('type', 'unknown')
    ts = fmt_time(entry.get('timestamp'))
    
    if msg_type != 'message':
        # Andere Event-Typen kurz anzeigen
        print(f"{C_DIM}[{ts}] [{msg_type}]{C_RST}", flush=True)
        return
    
    # Message Events
    msg = entry.get('message', {})
    role = msg.get('role', 'unknown')
    content = msg.get('content', [])
    
    # Tool Result (role == toolResult)
    if role == 'toolResult':
        name = msg.get('toolName', 'tool')
        content_items = msg.get('content', [])
        text_parts = []
        for item in content_items:
            if isinstance(item, dict) and item.get('type') == 'text':
                text_parts.append(item.get('text', ''))
        text = ''.join(text_parts) if text_parts else str(content_items)
        
        if len(text) > 400:
            text = text[:400] + f'... [{len(text)-400} more]'
        
        is_error = msg.get('isError', False)
        if is_error:
            print(f"{C_RESULT}[{ts}] ✗ {name}: {text}{C_RST}", flush=True)
        else:
            print(f"{C_RESULT}[{ts}] ← {name}: {text}{C_RST}", flush=True)
        return
    
    # Assistant/User messages - process content
    if isinstance(content, list):
        for item in content:
            if not isinstance(item, dict):
                continue
            
            item_type = item.get('type')
            
            # Tool Call (als content item!)
            if item_type == 'toolCall':
                name = item.get('name', 'tool')
                args = item.get('arguments', {})
                print_tool_call(ts, name, args)
            
            elif item_type == 'thinking':
                think = item.get('thinking', '').strip()
                if think:
                    lines = think.split('\n')
                    header = '💭'
                    indent = ' ' * calc_indent(ts, header)
                    for i, line in enumerate(lines):
                        if not line.strip():
                            continue
                        if i == 0:
                            print(f"{C_THINK}[{ts}] {header} {line}{C_RST}", flush=True)
                        else:
                            print(f"{C_THINK}{indent}{line}{C_RST}", flush=True)
            
            elif item_type == 'text':
                text = item.get('text', '').strip()
                if not text:
                    continue
                
                if role == 'assistant':
                    print_multiline(C_AST, ts, '⚡', text)
                elif role == 'user':
                    print_multiline(C_USER, ts, '👤', text)
                elif role == 'tool':
                    print_multiline(C_RESULT, ts, '🔧', text)
                elif role == 'system':
                    print_multiline(C_SYSTEM, ts, '🔧', text)
                else:
                    print_multiline(C_RAW, ts, f'[{role}]', text)
    
    elif isinstance(content, str) and content.strip():
        if role == 'assistant':
            print_multiline(C_AST, ts, '⚡', content)
        elif role == 'user':
            print_multiline(C_USER, ts, '👤', content)
        elif role == 'tool':
            print_multiline(C_RESULT, ts, '🔧', content)
        elif role == 'system':
            print_multiline(C_SYSTEM, ts, '🔧', content)
        else:
            print_multiline(C_RAW, ts, f'[{role}]', content)

def tail_forever(filepath):
    path = Path(filepath) if isinstance(filepath, str) else filepath
    print(f"{C_DIM}[tail] {path.name}{C_RST}", flush=True)
    
    entries_done = 0
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    print_compact(json.loads(line))
                    entries_done += 1
                except json.JSONDecodeError as e:
                    print(f"{C_DIM}[parse error: {e}]{C_RST}", flush=True)
    
    print(f"{C_DIM}[{entries_done} loaded, waiting...]{C_RST}", flush=True)
    last_size = os.path.getsize(path)
    
    while True:
        try:
            time.sleep(0.3)
            current = os.path.getsize(path)
            
            if current > last_size:
                with open(path, 'r', encoding='utf-8') as f:
                    f.seek(last_size)
                    for line in f:
                        line = line.strip()
                        if line:
                            try:
                                print_compact(json.loads(line))
                                entries_done += 1
                            except:
                                pass
                last_size = current
                
        except KeyboardInterrupt:
            print(f"\n{C_DIM}[exit]{C_RST}")
            sys.exit(0)
        except:
            time.sleep(1)

def main():
    filepath = sys.argv[1] if len(sys.argv) > 1 else get_latest_session()
    if not filepath:
        print("no session file")
        sys.exit(1)
    tail_forever(filepath)

if __name__ == '__main__':
    main()
