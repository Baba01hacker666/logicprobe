import requests
import argparse
import sys
import json
import time
import urllib3
import logging
import threading
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from itertools import permutations

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

BANNER = r"""
  _                 _      ____            _          
 | |    ___   __ _ (_) ___|  _ \ _ __ ___ | |__   ___ 
 | |   / _ \ / _` || |/ __| |_) | '__/ _ \| '_ \ / _ \
 | |__| (_) | (_| || | (__|  __/| | | (_) | |_) |  __/
 |_____\___/ \__, |/ |\___|_|   |_|  \___/|_.__/ \___|
             |___/ |__/                               
    
    Professional Business Logic Flaw Detector
    Made by baba01hacker
"""

class LogicProbe:
    def __init__(self, args, state_machine):
        self.base_url = args.url.rstrip('/')
        self.state_machine = state_machine
        self.session = requests.Session()
        self.timeout = args.timeout
        self.delay = args.delay
        self.proxies = {"http": args.proxy, "https": args.proxy} if args.proxy else None
        self.verify_ssl = not args.insecure
        self.verbose = args.verbose
        
        if args.headers:
            for h in args.headers:
                if ":" in h:
                    k, v = h.split(":", 1)
                    self.session.headers.update({k.strip(): v.strip()})
        if args.user_agent:
            self.session.headers.update({"User-Agent": args.user_agent})
            
    def close(self):
        self.session.close()

    def print_msg(self, level, msg):
        if level == "success":
            print(f"{Colors.OKGREEN}[+]{Colors.ENDC} {msg}")
        elif level == "info":
            if self.verbose:
                print(f"{Colors.OKBLUE}[*]{Colors.ENDC} {msg}")
        elif level == "warning":
            print(f"{Colors.WARNING}[!]{Colors.ENDC} {msg}")
        elif level == "error":
            print(f"{Colors.FAIL}[-]{Colors.ENDC} {msg}")

    def run_flow(self, flow, run_id=""):
        flow_str = " -> ".join(flow)
        prefix = f"[{run_id}] " if run_id else ""
        self.print_msg("info", f"{prefix}Executing flow: {flow_str}")
        self.session.cookies.clear() # Reset session per flow
        
        results = []
        for step_name in flow:
            if self.delay > 0:
                time.sleep(self.delay)
                
            step_def = self.state_machine.get("steps", {}).get(step_name)
            if not step_def:
                self.print_msg("error", f"{prefix}Step '{step_name}' not found in state machine.")
                return False, results
                
            endpoint = step_def.get("endpoint", "")
            method = step_def.get("method", "GET").upper()
            data = step_def.get("data", {})
            headers = step_def.get("headers", {})
            expected_status = step_def.get("expected_status", 200)
            
            url = f"{self.base_url}/{endpoint.lstrip('/')}"
            
            try:
                request_kwargs = {
                    "timeout": self.timeout, 
                    "headers": headers,
                    "proxies": self.proxies,
                    "verify": self.verify_ssl
                }
                
                if method in ["POST", "PUT", "PATCH"]:
                    request_kwargs["json"] = data
                else:
                    request_kwargs["params"] = data
                    
                resp = self.session.request(method, url, **request_kwargs)
                results.append((step_name, resp.status_code, len(resp.content)))
                
                if resp.status_code != expected_status:
                    msg = f"{prefix}Step {Colors.BOLD}{step_name}{Colors.ENDC} returned unexpected {resp.status_code} (Expected {expected_status})"
                    
                    # Logic flaw signal: Did a subsequent step succeed even though a prerequisite failed?
                    # E.g. Add to cart failed, but checkout succeeded
                    self.print_msg("warning", msg)
                else:
                    self.print_msg("info", f"{prefix}Step {step_name} OK ({resp.status_code})")
                    
            except requests.RequestException as e:
                self.print_msg("error", f"{prefix}Request failed at step {step_name}: {str(e)}")
                return False, results
                
        return True, results
        
    def fuzz_flows(self, threads):
        steps = list(self.state_machine.get("steps", {}).keys())
        max_steps = self.state_machine.get("config", {}).get("max_fuzz_length", len(steps))
        
        if len(steps) > max_steps:
            self.print_msg("warning", f"Too many steps for full permutation. Limiting fuzzing length to {max_steps} steps.")
            steps = steps[:max_steps]
            
        all_perms = list(permutations(steps))
        print(f"{Colors.OKCYAN}[*]{Colors.ENDC} Fuzzing {len(all_perms)} permutations of {len(steps)} steps across {threads} threads...")
        
        def _task(i, perm):
            success, res = self.run_flow(list(perm), run_id=f"P{i}")
            return perm, res
            
        with ThreadPoolExecutor(max_workers=threads) as executor:
            futures = [executor.submit(_task, i, perm) for i, perm in enumerate(all_perms)]
            for f in as_completed(futures):
                perm, res = f.result()
                # Post-analysis: we can identify interesting anomalies here
                # E.g., if checkout returned 200 without cart
                pass
                
        self.print_msg("success", "Fuzzing complete. Review output for anomalies.")

def load_state_machine(file_path):
    try:
        with open(file_path, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"{Colors.FAIL}[-]{Colors.ENDC} Failed to load state machine: {e}")
        return None

def main():
    print(Colors.OKCYAN + BANNER + Colors.ENDC)
    parser = argparse.ArgumentParser(description="LogicProbe - Advanced Business Logic Flaw Fuzzer")
    
    # Required
    parser.add_argument("-u", "--url", required=True, help="Target base URL")
    parser.add_argument("-f", "--file", required=True, help="State machine JSON file")
    
    # Execution mode
    mode_group = parser.add_argument_group("Execution Modes")
    mode_group.add_argument("--fuzz", action="store_true", help="Fuzz state transitions (out of order execution)")
    mode_group.add_argument("-t", "--threads", type=int, default=5, help="Threads for fuzzing (default: 5)")
    
    # HTTP Options
    http_group = parser.add_argument_group("HTTP Configuration")
    http_group.add_argument("-H", "--headers", nargs="*", help="Custom headers")
    http_group.add_argument("-A", "--user-agent", help="Custom User-Agent")
    http_group.add_argument("-x", "--proxy", help="HTTP/HTTPS Proxy")
    http_group.add_argument("-k", "--insecure", action="store_true", help="Disable SSL verification")
    http_group.add_argument("--timeout", type=int, default=10, help="Timeout in seconds")
    http_group.add_argument("--delay", type=float, default=0, help="Delay between requests")
    
    # Output
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose logging")
    
    args = parser.parse_args()
    
    sm = load_state_machine(args.file)
    if not sm:
        sys.exit(1)
        
    probe = LogicProbe(args, sm)
    try:
        if args.fuzz:
            probe.fuzz_flows(args.threads)
        else:
            flows = sm.get("flows", [])
            if not flows:
                probe.print_msg("error", "No 'flows' defined in state machine. Add them or use --fuzz")
            else:
                for idx, flow in enumerate(flows):
                    probe.run_flow(flow, run_id=f"Flow-{idx+1}")
                    print("-" * 40)
    except KeyboardInterrupt:
        print("\n")
        probe.print_msg("warning", "Execution interrupted by user.")
    finally:
        probe.close()

if __name__ == "__main__":
    main()
