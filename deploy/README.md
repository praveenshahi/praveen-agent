# Deploying the Praveen Agent to `agent.amoris.in`

Everything runs on your VPS. Nothing runs on your laptop — when your
laptop is off, the agent keeps serving.

```
   INTERNET → nginx (443, agent.amoris.in)  ── on VPS ──┐
                                                        │
                                                        ▼
                             uvicorn on 127.0.0.1:8080  ── on VPS ──┐
                                     (systemd service)              │
                                                                    ▼
                                                          knowledge/ + LLM
                                                          (via OpenRouter)
```

## Prerequisites

- A VPS you already own (the one serving amoris.in).
- `agent.amoris.in` DNS `A` record pointing at that VPS's IPv4 (and
  `AAAA` for IPv6 if you have one).
- Python 3.10+ available (`python3 -V`).
- nginx already installed.
- certbot installed (`sudo apt install -y python3-certbot-nginx`).

## Steps

### 1. Install the service

```bash
# Dedicated non-login user
sudo useradd --system --no-create-home --shell /usr/sbin/nologin praveen-agent
sudo mkdir -p /opt/praveen-agent && sudo chown praveen-agent: /opt/praveen-agent

# Clone (use SSH if you prefer)
sudo -u praveen-agent git clone https://github.com/praveenshahi/praveen-agent.git /opt/praveen-agent

# Venv + deps
sudo -u praveen-agent python3 -m venv /opt/praveen-agent/.venv
sudo -u praveen-agent /opt/praveen-agent/.venv/bin/pip install -r /opt/praveen-agent/requirements.txt
sudo -u praveen-agent /opt/praveen-agent/.venv/bin/pip install -e /opt/praveen-agent
```

### 2. Configure env

```bash
sudo cp /opt/praveen-agent/deploy/praveen-agent.env.example /etc/praveen-agent.env
sudo nano /etc/praveen-agent.env      # set OPENROUTER_API_KEY
sudo chown root:root /etc/praveen-agent.env
sudo chmod 600 /etc/praveen-agent.env
```

### 3. Register + start the systemd unit

```bash
sudo cp /opt/praveen-agent/deploy/praveen-agent.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now praveen-agent
systemctl status praveen-agent            # should be "active (running)"

# Local smoke test — no TLS needed
curl -s http://127.0.0.1:8080/health
curl -s http://127.0.0.1:8080/.well-known/agent-card.json | head
```

### 4. nginx site

Two files: the rate-limit zone lives in `http{}` (via `conf.d/`), the
site block itself in `sites-available/`. Install a minimal HTTP-only
bootstrap first so certbot can complete its ACME HTTP-01 challenge,
then swap in the hardened HTTPS config.

```bash
# Rate-limit zone (loaded from http{} via /etc/nginx/conf.d/*)
sudo cp /opt/praveen-agent/deploy/nginx-conf.d-praveen-agent-limits.conf \
        /etc/nginx/conf.d/praveen-agent-limits.conf

# Bootstrap: HTTP-only site so certbot HTTP-01 can complete
sudo tee /etc/nginx/sites-available/agent.amoris.in >/dev/null <<'CONF'
server {
    listen 80;
    listen [::]:80;
    server_name agent.amoris.in;
    location ^~ /.well-known/acme-challenge/ { root /var/www/certbot; }
    location / { proxy_pass http://127.0.0.1:8080; proxy_set_header Host $host; }
}
CONF
sudo mkdir -p /var/www/certbot
sudo ln -sfn /etc/nginx/sites-available/agent.amoris.in \
             /etc/nginx/sites-enabled/agent.amoris.in
sudo nginx -t && sudo systemctl reload nginx

# TLS via Let's Encrypt
sudo certbot --nginx -d agent.amoris.in \
     --non-interactive --agree-tos \
     --email praveenshahi13@gmail.com --redirect

# Now install the hardened config in place of the bootstrap
sudo cp /opt/praveen-agent/deploy/nginx-agent.amoris.in.conf \
        /etc/nginx/sites-available/agent.amoris.in
sudo nginx -t && sudo systemctl reload nginx
```

### 5. End-to-end verification

```bash
# From your laptop
curl -s https://agent.amoris.in/health
curl -s https://agent.amoris.in/.well-known/agent-card.json | jq
curl -s -X POST https://agent.amoris.in/agent \
  -H 'content-type: application/json' \
  -d '{"message":"What is Amoris?"}' | jq

# A2A JSON-RPC
curl -s -X POST https://agent.amoris.in/a2a \
  -H 'content-type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"message/send","params":{"message":{"role":"user","parts":[{"kind":"text","text":"What is Amoris?"}]}}}' | jq
```

### 6. Cross-link amoris.in

Add [`amoris-site-embed.html`](amoris-site-embed.html) to the site-wide
`<head>` of `amoris.in` (in AMORISGTM-stardrive). This gives the site:

- `<link rel="alternate">` pointing at the Agent Card and `llms.txt`,
  so agents crawling the marketing site discover the A2A endpoint;
- JSON-LD graph tying the Praveen `Person`, Amoris `Organization` and
  the `SoftwareApplication` agent together by `@id`, so answer engines
  treat them as one entity network.

## Upgrading

```bash
cd /opt/praveen-agent
sudo -u praveen-agent git pull
sudo -u praveen-agent /opt/praveen-agent/.venv/bin/pip install -r requirements.txt
sudo systemctl restart praveen-agent
```

## Rolling back

```bash
cd /opt/praveen-agent
sudo -u praveen-agent git log --oneline -5              # find the prior SHA
sudo -u praveen-agent git checkout <sha>
sudo systemctl restart praveen-agent
```

## Log inspection

```bash
journalctl -u praveen-agent -f            # tail live
journalctl -u praveen-agent --since=1h    # last hour
```
