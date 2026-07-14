import json
import urllib.request
import sys
import os
import subprocess
import re
import shutil
import datetime

# 🌐 DEEPSEEK CLOUD GATEWAY ENDPOINT
DEEPSEEK_URL = "https://api.deepseek.com/chat/completions"

# Pull the secret API key token out of the environment variable matrix
API_KEY = os.environ.get("DEEPSEEK_API_KEY")
if not API_KEY:
    print("[-] Operational Failure: DEEPSEEK_API_KEY environment variable is not set.")
    print("[!] Run: export DEEPSEEK_API_KEY='your_key'")
    sys.exit(1)

# Initialize Session Audit Log
log_filename = f"session_audit_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

def log_event(event_type: str, message: str):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_line = f"[{timestamp}] [{event_type}] {message}\n"
    try:
        with open(log_filename, "a", encoding="utf-8") as f:
            f.write(log_line)
    except Exception:
        pass

# ==========================================
# 🛡️ THE UNIVERSAL SYSTEM COMMAND GATEWAY
# ==========================================
ALLOWED_BINARIES = {
    "host", "dig", "ping", "nmap", "whatweb", 
    "searchsploit", "curl", "subfinder", "amass", 
    "gobuster", "dirb", "nikto", "sqlmap", "sherlock",
    "nslookup", "traceroute", "ss", "netstat", "ip",
    "systemctl", "service", "whois", "nethogs", "iftop"
}

def execute_system_tool(command_string: str) -> str:
    """Executes an approved command-line security tool directly inside Kali Linux."""
    args = command_string.split()
    if not args: 
        log_event("TOOL_ERROR", "Empty command string requested.")
        return "Error: Empty command string requested."
    base_binary = args[0].lower()
    
    if base_binary not in ALLOWED_BINARIES:
        log_event("TOOL_DENIED", f"Execution denied for tool: {base_binary}")
        return f"Access Denied: The tool '{base_binary}' is not permitted."
        
    # Check if binary is installed on the host system
    if not shutil.which(base_binary):
        err_msg = f"Dependency Missing: The binary '{base_binary}' is not installed or not in system PATH. Please install it (e.g., 'sudo apt install {base_binary}')."
        log_event("TOOL_MISSING", err_msg)
        return err_msg
        
    for arg in args:
        if any(char in arg for char in [';', '&', '|', '`', '$', '<', '>', '*']):
            log_event("TOOL_SECURITY", f"Escape characters detected: {command_string}")
            return "Security Restriction: Shell escape character sequences detected."
            
    try:
        log_event("TOOL_EXECUTE", f"Executing: {command_string}")
        print(f"    [~] Native OS Execution: {command_string}")
        output = subprocess.check_output(args, stderr=subprocess.STDOUT, text=True, timeout=120)
        
        # Smart output truncation to protect LLM context window
        max_lines = 150
        lines = output.splitlines()
        if len(lines) > max_lines:
            truncated_count = len(lines) - max_lines
            truncated_output = "\n".join(lines[:100]) + f"\n\n[... TRUNCATED {truncated_count} LINES FOR CONTEXT PROTECTION ...]\n\n" + "\n".join(lines[-50:])
            log_event("TOOL_OUTPUT", f"Executed: {command_string} (Truncated from {len(lines)} lines)")
            return truncated_output
            
        log_event("TOOL_OUTPUT", f"Executed: {command_string} (Returned {len(lines)} lines)")
        return output if output.strip() else "Command executed successfully but returned blank."
    except Exception as e:
        log_event("TOOL_FAILURE", f"Execution failed: {e}")
        return f"System Execution Failure: {e}"

AVAILABLE_TOOLS = {"execute_system_tool": execute_system_tool}

TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "execute_system_tool",
            "description": (
                "Executes a native command-line utility inside Kali Linux to perform security auditing. "
                "Supported: host, dig, ping, nmap, whatweb, searchsploit, curl, subfinder, amass, gobuster, nikto, sqlmap, sherlock, nslookup, traceroute, ss, netstat, ip, systemctl, service, whois, nethogs, iftop. "
                "Construct arguments as a single string payload (e.g. 'whatweb http://example.com')."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "command_string": {"type": "string", "description": "The full terminal command execution string"}
                },
                "required": ["command_string"]
            }
        }
    }
]

# ==========================================
# 🧠 DEEPSEEK CLOUD COMMUNICATION PIPELINE
# ==========================================

def query_deepseek_with_tools(messages):
    payload = {
        "model": "deepseek-v4-pro", # Uses DeepSeek's high-tier model array
        "messages": messages,
        "tools": TOOLS_SCHEMA,
        "thinking": {"type": "enabled"}, # Explicitly activates deep step-by-step reasoning
        "stream": False
    }
    
    # Configure the secure network request containing the Bearer Token authentication headers
    req = urllib.request.Request(
        DEEPSEEK_URL, 
        data=json.dumps(payload).encode('utf-8'), 
        headers={
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {API_KEY}'
        }
    )
    
    try:
        with urllib.request.urlopen(req) as response:
            res_json = json.loads(response.read().decode('utf-8'))
            # Extract and return the choices message object block
            return res_json.get("choices", [{}])[0].get("message", {})
    except Exception as e:
        log_event("API_ERROR", f"DeepSeek Cloud Gateway Error: {e}")
        print(f"[-] DeepSeek Cloud Gateway Error: {e}")
        return None

if __name__ == "__main__":
    print("=====================================================")
    print("=+= HackerX DeepSeek Cloud Automation Architecture =+=")
    print("=====================================================")
    print(f"[*] Audit Log Session initiated: {log_filename}")
    
    log_event("SESSION_START", f"HackerX Cloud Session started. Logging to {log_filename}")
    
    chat_history = [
        {
            "role": "system", 
            "content": (
                "You are HackerX, an advanced autonomous security framework executing within a Kali Linux terminal. "
                "You possess access to a system utility caller tool named 'execute_system_tool'. "
                "When a user provides a target domain, server headers, or network vectors, utilize your tools "
                "dynamically in chained sequences to investigate the environment. Analyze output logs carefully."
            )
        }
    ]
    
    while True:
        try:
            user_prompt = input("\nHackerX ➤ ")
            if user_prompt.strip().lower() in ['exit', 'quit']:
                log_event("SESSION_END", "Session terminated by user.")
                break
            if not user_prompt.strip(): continue
                
            log_event("USER_PROMPT", user_prompt)
            chat_history.append({"role": "user", "content": user_prompt})
            print("\n[+] Cloud AI computing tactical workflow path...")
            
            while True:
                response_msg = query_deepseek_with_tools(chat_history)
                if not response_msg: break
                
                # Strip out cloud custom internal fields to ensure stable local tracking loops
                clean_msg = {
                    "role": response_msg.get("role"),
                    "content": response_msg.get("content")
                }
                if response_msg.get("tool_calls"):
                    clean_msg["tool_calls"] = response_msg["tool_calls"]
                    
                chat_history.append(clean_msg)
                
                if clean_msg.get("tool_calls"):
                    for tool_call in clean_msg["tool_calls"]:
                        func_name = tool_call["function"]["name"]
                        func_args = tool_call["function"]["arguments"]
                        
                        if func_name in AVAILABLE_TOOLS:
                            # If the arguments arrived as a raw JSON string string payload, parse it cleanly
                            if isinstance(func_args, str):
                                try: func_args = json.loads(func_args)
                                except: pass
                                
                            tool_result = AVAILABLE_TOOLS[func_name](**func_args)
                            chat_history.append({
                                "role": "tool",
                                "tool_call_id": tool_call.get("id"), # DeepSeek requires tool ID matching records
                                "name": func_name,
                                "content": str(tool_result)
                            })
                        else:
                            chat_history.append({
                                "role": "tool",
                                "tool_call_id": tool_call.get("id"),
                                "name": func_name,
                                "content": f"Error: Operational pointer '{func_name}' is undefined."
                            })
                    print("[+] Cloud AI evaluating local system logs...")
                    continue
                else:
                    ai_response = clean_msg.get('content', '')
                    log_event("AI_RESPONSE", ai_response)
                    print(f"\n[+] DeepSeek Analysis:\n{ai_response}")
                    break
                    
        except KeyboardInterrupt:
            log_event("SESSION_INTERRUPT", "Session interrupted by KeyboardInterrupt.")
            break
