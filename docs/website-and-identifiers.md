# Website and identifiers

Every identifier in AIRISM-KG starts with `https://w3id.org/airism`. The aim is that each of them can be opened in a browser, and read by a program, for a long time. Three pieces work together:

```
https://w3id.org/airism/risk/atlas-jailbreaking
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

This writes `site/`: a home page with the analysis, one HTML page and one Turtle file per risk, motif, system and mitigation, the ontology files under `site/ontology/` and the graph under `site/data/`.

To look at it locally: `python -m http.server 8000 --directory site`, then open <http://localhost:8000>.

## Build and run the container

```sh
docker build -f deploy/Dockerfile -t airism-kg-site .
docker run -d -p 8080:8080 airism-kg-site
```

The container holds the site as it was when the image was built. After the graph changes, build the site and the image again.

| Request | Answer |
| --- | --- |
| `/` | the home page; the ontology if the client asks for Turtle |
| `/risk/<id>`, `/motif/<id>`, `/system/<id>`, `/mitigation/<id>` | the page of the entry; its Turtle description if the client asks for Turtle |
| `/motif/<id>/<part>`, `/system/<id>/<part>` | forwards to the entry the part belongs to |
| `/ontology/*.ttl`, `/data/*` | the files |

A client asks for Turtle by sending the header `Accept: text/turtle`:

```sh
curl -L -H "Accept: text/turtle" https://w3id.org/airism/risk/atlas-jailbreaking
```

The instructions for the people who run the server are in [`deploy/README.md`](../deploy/README.md).


