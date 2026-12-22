# AIRISP-KG website: deployment

A static website in one container. It serves the HTML pages of AIRISP-KG, the ontology files and the knowledge graph files. There is no database and no state; the container can be replaced at any time.

## What the server must provide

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

The site must be reachable under one fixed public HTTPS address. The persistent identifiers at w3id.org redirect to this address, so it should not change later.

If the site is published under a path (such as `/airisp/`), the reverse proxy must remove that path before it passes the request on. All links inside the site are relative, so no other setting is needed. Example for nginx as reverse proxy:

```
location /airisp/ {
    proxy_pass http://127.0.0.1:8080/;
    proxy_set_header Host $host;
}
```

The proxy must pass the request header `Accept` unchanged (the default).

## What the container answers

| Request | Answer |
| --- | --- |
| `/` | home page: search and filter the risk patterns |
| `/` with `Accept: text/turtle` | the ontology, `ontology/airkg.ttl` |
| `/ontology/airkg.ttl`, `/ontology/contexts.ttl`, `/ontology/shapes.ttl` | ontology files, `text/turtle` |
| `/data/risk-patterns.ttl`, `/data/risk-pattern-shapes.ttl`, `/data/risks-and-mitigations.ttl` | knowledge graph files |
| `/risk/<id>`, `/mitigation/<id>` | HTML page of the entry; with `Accept: text/turtle` its Turtle description |
| `/data/pattern/<pattern>/<risk>` | redirect (303) to the pattern on the home page; with `Accept: text/turtle` its Turtle description |
| `/data/pattern/<pattern>/ac`, `/data/pattern/<pattern>/p1` … | redirect (303) to the pattern they belong to |
| `/data/pattern-shape/<pattern>-<risk>` | redirect (303) to the risk pattern of the shape |

Every answer carries `Access-Control-Allow-Origin: *`, so the files can be loaded by web tools.

## Build the image
The site is generated from the knowledge graph, then packed into the image. Run from the repository root:

```
make site
docker build -f deploy/Dockerfile -t airisp-kg-site .
docker save airisp-kg-site -o airisp-kg-site.tar
```

To update the public site, build a new image, hand over the new `.tar`, and restart the container with it.
