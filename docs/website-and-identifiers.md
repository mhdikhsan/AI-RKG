# Website and identifiers

Every identifier in AIRISP-KG starts with `https://w3id.org/airisp`. The aim is that each of them can be opened in a browser, and read by a program, for a long time. Three pieces work together:

```
https://w3id.org/airisp/risk/atlas-jailbreaking
        │
        │  w3id.org forwards the request
        ▼
https://<our server>/risk/atlas-jailbreaking
        │
        │  the website answers with a page, or with RDF if the client asks for it
        ▼
HTML page  or  Turtle description
```

- **w3id.org** is a free service that only forwards requests. If the website moves, the forward is changed and the identifiers stay the same.
- **The website** is a folder of static files built from the graph.
- **The container** serves that folder and picks the right format.

## Build the website

```sh
python -m scripts.run site
```

This writes `site/`: a home page to filter and open the risk patterns, one HTML page and one Turtle file per risk, mitigation and context value, one Turtle file per risk pattern, the ontology files under `site/ontology/` and the graph under `site/data/`. The risk patterns are read from `build/risk-patterns.ttl` and `build/risk-pattern-shapes.ttl`.

To look at it locally: `python -m http.server 8000 --directory site`, then open <http://localhost:8000>.

## Build and run the container

```sh
docker build -f deploy/Dockerfile -t airisp-kg-site .
docker run -d -p 8080:8080 airisp-kg-site
```

The container holds the site as it was when the image was built. After the graph changes, build the site and the image again.

| Request | Answer |
| --- | --- |
| `/` | the home page; the ontology if the client asks for Turtle |
| `/risk/<id>`, `/mitigation/<id>` | the page of the entry; its Turtle description if the client asks for Turtle |
| `/data/pattern/<pattern>/<risk>` | forwards to the pattern on the home page; its Turtle description if the client asks for Turtle |
| `/data/pattern/<pattern>/<part>`, `/data/pattern-shape/<pattern>-<risk>` | forwards to the pattern it belongs to |
| `/#<term>` | the context value or ontology term, e.g. `https://w3id.org/airisp#RiskPattern` |
| `/ontology/*.ttl`, `/data/*` | the files |

A client asks for Turtle by sending the header `Accept: text/turtle`:

```sh
curl -L -H "Accept: text/turtle" https://w3id.org/airisp/risk/atlas-jailbreaking
```

The instructions for the people who run the server are in [`deploy/README.md`](../deploy/README.md).


