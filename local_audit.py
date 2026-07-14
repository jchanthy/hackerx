import json
import urllib.request
import sys
import os
import subprocess
import re
import shutil
import datetime

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"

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

# A whitelist of allowed base binaries to prevent destructive accidental execution (like rm -rf)
ALLOWED_BINARIES = {
    "host", "dig", "ping", "nmap", "whatweb", 
    "searchsploit", "curl", "subfinder", "amass", 
    "gobuster", "dirb", "nikto", "sqlmap", "sherlock",
    "nslookup", "traceroute", "ss", "netstat", "ip",
    "systemctl", "service", "whois", "nethogs", "iftop"
}

def execute_system_tool(command_string: str) -> str:
    """
    Executes an approved command-line security tool directly inside Kali Linux.
    Supported tools include: host, dig, ping, nmap, whatweb, searchsploit, curl, subfinder, gobuster, dirb, nikto, sqlmap, nslookup, traceroute, ss, netstat, ip, systemctl, service, whois, nethogs, iftop.
    """
    args = command_string.split()
    if not args:
        log_event("TOOL_ERROR", "Empty command string requested.")
        return "Error: Empty command string requested."
        
    base_binary = args[0].lower()
    
    # Enforce whitelist security restriction
    if base_binary not in ALLOWED_BINARIES:
        log_event("TOOL_DENIED", f"Execution denied for tool: {base_binary}")
        return f"Access Denied: The tool '{base_binary}' is not in HackerX's allowed toolset matrix."
        
    # Check if binary is installed on the host system
    if not shutil.which(base_binary):
        err_msg = f"Dependency Missing: The binary '{base_binary}' is not installed or not in system PATH. Please install it (e.g., 'sudo apt install {base_binary}')."
        log_event("TOOL_MISSING", err_msg)
        return err_msg
        
    # Additional sanitization block: block shell redirection/chaining characters to stop command injection
    for arg in args:
        if any(char in arg for char in [';', '&', '|', '`', '$', '<', '>', '*']):
            log_event("TOOL_SECURITY", f"Escape characters detected: {command_string}")
            return "Security Restriction: Command contains invalid payload characters or shell escape attempts."
            
    try:
        log_event("TOOL_EXECUTE", f"Executing: {command_string}")
        print(f"    [~] Native OS Execution: {command_string}")
        # Run the command with a tight timeout so the terminal never hangs indefinitely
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
        return output if output.strip() else "Command executed successfully but returned a completely blank output buffer."
    except subprocess.TimeoutExpired:
        log_event("TOOL_TIMEOUT", f"Command timed out: {command_string}")
        return f"Execution Error: The command tracking timed out after 120 seconds."
    except Exception as e:
        log_event("TOOL_FAILURE", f"Execution failed: {e}")
        return f"System Execution Failure: {e}"

# --- Bind the Universal Gateway to the Registry Map ---
AVAILABLE_TOOLS = {
    "execute_system_tool": execute_system_tool
}

# --- Give the AI full instructions on how to use the entire OS toolset ---
TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "execute_system_tool",
            "description": (
                "Executes a native command-line utility inside Kali Linux to perform security auditing. "
                "You can call host, dig, ping, nmap, whatweb, searchsploit, curl, subfinder, gobuster, dirb, nikto, sqlmap, nslookup, traceroute, ss, netstat, ip, systemctl, service, whois, nethogs, or iftop. "
                "Construct the arguments cleanly as a single string string payload (e.g. 'nmap -F 127.0.0.1')."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "command_string": {
                        "type": "string", 
                        "description": "The exact full terminal command to execute (e.g., 'whatweb http://example.com')"
                    }
                },
                "required": ["command_string"]
            }
        }
    }
]

# ==========================================
# 🧠 COGNITIVE LIFE LOOP
# ==========================================

def query_ollama_with_tools(messages):
    payload = {
        "model": "llama3.2:latest",
        "messages": messages,
        "tools": TOOLS_SCHEMA,
        "stream": False
    }
    req = urllib.request.Request(OLLAMA_URL, data=json.dumps(payload).encode('utf-8'), headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req) as response:
            return json.loads(response.read().decode('utf-8')).get("message", {})
    except Exception as e:
        log_event("API_ERROR", f"API Gateway Network Error: {e}")
        print(f"[-] API Gateway Network Error: {e}")
        return None

if __name__ == "__main__":
    print("=====================================================")
    print("=+= HackerX Multi-Tool Intelligent Kali Framework =+=")
    print("=====================================================")
    print(f"[*] Audit Log Session initiated: {log_filename}")
    print("Type 'exit' to disconnect. System commands are native.\n")
    
    log_event("SESSION_START", f"HackerX Local Session started. Logging to {log_filename}")
    
    chat_history = [
        {
            "role": "system", 
            "content": (
                "You are HackerX, an advanced autonomous security framework executing within a Kali Linux environment. "
                "You possess access to a universal terminal executive tool called 'execute_system_tool'. "
                "When requested to analyze networks, web targets, subdomains, or exploits, you should construct the exact "
                "terminal command strings required, execute them, analyze the text output logs sequentially, and continue "
                "calling tools in a chain until your assessment objective is complete. "
                "Frame all final analysis strictly for authorized security professionals."
            )
        }
    ]
    
    while True:
        try:
            user_prompt = input("\nHackerX ➤ ")
            if user_prompt.strip().lower() in ['exit', 'quit']:
                print("[*] Terminating interface matrix. Goodbye.")
                log_event("SESSION_END", "Session terminated by user.")
                break
            if not user_prompt.strip():
                continue
                
            log_event("USER_PROMPT", user_prompt)
            chat_history.append({"role": "user", "content": user_prompt})
            print("\n[+] AI calculating tactical workflow path...")
            
            while True:
                response_msg = query_ollama_with_tools(chat_history)
                if not response_msg:
                    break
                    
                chat_history.append(response_msg)
                
                if response_msg.get("tool_calls"):
                    for tool_call in response_msg["tool_calls"]:
                        func_name = tool_call["function"]["name"]
                        func_args = tool_call["function"]["arguments"]
                        
                        if func_name in AVAILABLE_TOOLS:
                            # Invoke the universal system shell caller
                            tool_result = AVAILABLE_TOOLS[func_name](**func_args)
                            chat_history.append({
                                "role": "tool",
                                "content": str(tool_result)
                            })
                        else:
                            chat_history.append({
                                "role": "tool",
                                "content": f"Error: Operational pointer '{func_name}' is undefined."
                            })
                    print("[+] AI evaluating system output logs...")
                    continue
                else:
                    ai_response = response_msg.get('content', '')
                    log_event("AI_RESPONSE", ai_response)
                    print(f"\n[+] AI Analysis:\n{ai_response}")
                    break
                    
        except KeyboardInterrupt:
            print("\n[*] Interface execution interrupted.")
            log_event("SESSION_INTERRUPT", "Session interrupted by KeyboardInterrupt.")
            break
