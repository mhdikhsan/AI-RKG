# Deployment

A static website in one container, without database or state. The container can be replaced at any time.

## Requirements

| Item | Value |
| --- | --- |
| Image | `airisp-kg-site` (built from this repository, about 60 MB) |
| Port inside the container | 8080 (HTTP) |
| User | not root (`nginx`, uid 101) |
| Volumes | none |
| Environment variables | none |
| Outgoing connections | none |
| TLS | not in the container; terminate HTTPS at the reverse proxy |

## Run

```
docker load -i airisp-kg-site.tar
docker run -d --name airisp-kg-site --restart unless-stopped -p 8080:8080 airisp-kg-site
```

Or with Compose: `docker compose -f deploy/docker-compose.yml up -d`.

Check: `curl -I http://localhost:8080/` returns `200`.

## Public address

The identifiers at w3id.org redirect to one fixed HTTPS address, so it should not change.

Under a path (such as `/airisp/`), the reverse proxy must remove that path. Links inside the site are relative. Example for nginx:

```
location /airisp/ {
    proxy_pass http://127.0.0.1:8080/;
    proxy_set_header Host $host;
}
```

The proxy must pass the header `Accept` unchanged (the default).

## Requests

| Request | Answer |
| --- | --- |
| `/` | home page: search and filter the risk patterns |
| `/` with `Accept: text/turtle` | the AIRISP ontology (served as `ontology/airkg.ttl`) |
| `/ontology/airkg.ttl`, `/ontology/contexts.ttl`, `/ontology/shapes.ttl` | ontology files, `text/turtle` |
| `/data/risk-patterns.ttl`, `/data/risk-pattern-shapes.ttl`, `/data/risks-and-mitigations.ttl` | knowledge graph files |
| `/risk/<id>`, `/mitigation/<id>` | HTML page of the entry; with `Accept: text/turtle` its Turtle description |
| `/data/pattern/<pattern>/<risk>` | redirect (303) to the pattern on the home page; with `Accept: text/turtle` its Turtle description |
| `/data/pattern/<pattern>/ac`, `/data/pattern/<pattern>/p1` … | redirect (303) to the pattern they belong to |
| `/data/pattern-shape/<pattern>-<risk>` | redirect (303) to the risk pattern of the shape |

Every answer carries `Access-Control-Allow-Origin: *`.

## Build the image

From the repository root:

```
make site
docker build -f deploy/Dockerfile -t airisp-kg-site .
docker save airisp-kg-site -o airisp-kg-site.tar
```

To update the site, build a new image and restart the container with it.
