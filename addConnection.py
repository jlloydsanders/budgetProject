"""
teller_connect.py

Launches a local web server with Teller Connect so you can enroll
a new bank (e.g. Huntington) and capture the access token.

Usage:
    python teller_connect.py
"""

import http.server
import json
import webbrowser
import threading

# ── CONFIG ──────────────────────────────────────────────────────────────────
APP_ID      = "app_pqbvhrmir572k1h1sm000"          # Your Teller application ID
ENVIRONMENT = "development"         # "sandbox", "development", or "production"
CERT_PATH   = "teller\certificate.pem"     # Path to your Teller client certificate
KEY_PATH    = "teller\private_key.pem"     # Path to your Teller private key
PORT        = 8765
# ────────────────────────────────────────────────────────────────────────────

HTML = f"""
<!DOCTYPE html>
<html>
<head>
  <title>Teller - Add Bank</title>
  <style>
    body {{ font-family: sans-serif; display: flex; flex-direction: column;
           align-items: center; justify-content: center; height: 100vh; margin: 0; }}
    button {{ padding: 14px 28px; font-size: 16px; background: #2563eb;
              color: white; border: none; border-radius: 8px; cursor: pointer; }}
    button:hover {{ background: #1d4ed8; }}
    #result {{ margin-top: 24px; padding: 16px; background: #f0fdf4;
               border: 1px solid #86efac; border-radius: 8px; display: none;
               max-width: 600px; word-break: break-all; }}
    #result h3 {{ margin: 0 0 8px 0; color: #166534; }}
  </style>
</head>
<body>
  <h2>Connect a New Bank Account</h2>
  <p>Click below to open Teller Connect and link Huntington Bank.</p>
  <button id="connect-btn">Connect Bank</button>

  <div id="result">
    <h3>✅ Enrollment Successful!</h3>
    <p><strong>Access Token:</strong> <span id="token"></span></p>
    <p><strong>Enrollment ID:</strong> <span id="enrollment-id"></span></p>
    <p><strong>Institution:</strong> <span id="institution"></span></p>
    <p style="color:#6b7280; font-size:13px;">
      Copy your access token above — it has been sent to the server and printed in your terminal.
    </p>
  </div>

  <script src="https://cdn.teller.io/connect/connect.js"></script>
  <script>
    var tellerConnect = TellerConnect.setup({{
      applicationId: "{APP_ID}",
      environment:   "{ENVIRONMENT}",
      institution:   "huntington",   // pre-selects Huntington — remove to show all banks
      onSuccess: function(enrollment) {{
        // Show result on the page
        document.getElementById("token").textContent        = enrollment.accessToken;
        document.getElementById("enrollment-id").textContent = enrollment.enrollment.id;
        document.getElementById("institution").textContent  = enrollment.enrollment.institution.name;
        document.getElementById("result").style.display = "block";

        // Send token back to our Python server
        fetch("/enrollment", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify(enrollment)
        }});
      }},
      onExit: function() {{
        console.log("Teller Connect closed.");
      }}
    }});

    document.getElementById("connect-btn").onclick = function() {{
      tellerConnect.open();
    }};
  </script>
</body>
</html>
"""

received_token = None

class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(HTML.encode())

    def do_POST(self):
        global received_token
        if self.path == "/enrollment":
            length = int(self.headers.get("Content-Length", 0))
            body   = json.loads(self.rfile.read(length))

            access_token   = body.get("accessToken")
            enrollment_id  = body.get("enrollment", {}).get("id")
            institution    = body.get("enrollment", {}).get("institution", {}).get("name")

            received_token = access_token

            print("\n" + "="*60)
            print("✅  NEW ENROLLMENT CAPTURED")
            print("="*60)
            print(f"  Institution  : {institution}")
            print(f"  Enrollment ID: {enrollment_id}")
            print(f"  Access Token : {access_token}")
            print("="*60)
            print("\n⚠️  Save this token — store it alongside your Chase token.\n")

            # Optional: append to a local tokens file
            with open("teller/teller_tokens.json", "a") as f:
                json.dump({
                    "institution":   institution,
                    "enrollment_id": enrollment_id,
                    "access_token":  access_token
                }, f)
                f.write("\n")
            print("Token appended to teller_tokens.json")

            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK")

    def log_message(self, format, *args):
        pass  # Suppress default request logs


def main():
    server = http.server.HTTPServer(("localhost", PORT), Handler)
    url = f"http://localhost:{PORT}"
    print(f"\nStarting Teller Connect server at {url}")
    print("Opening browser... Click 'Connect Bank' to enroll Huntington.\n")

    threading.Timer(1.0, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")


if __name__ == "__main__":
    main()