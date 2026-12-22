# Website and identifiers

Every identifier starts with `https://w3id.org/airisp`. w3id.org forwards the request to the website, which answers with a page, or with Turtle if the client asks for it:

```sh
curl -L -H "Accept: text/turtle" https://w3id.org/airisp/risk/atlas-jailbreaking
```

If the website moves, only the forward changes; the identifiers stay the same.

## Build and view

```sh
python -m scripts.run site
python -m http.server 8000 --directory site
```

`site/` holds the start page with the risk patterns, one page and one Turtle file per risk, mitigation and context value, one Turtle file per risk pattern, and the files for download. The simple server above does not answer with Turtle; the container does.

## Serve

```sh
docker build -f deploy/Dockerfile -t airisp-kg-site .
docker run -d -p 8080:8080 airisp-kg-site
```

The image holds the site as it was at build time. After a change of the graph, build the site and the image again. All request paths and the notes for server operators: [deploy/README.md](../deploy/README.md).
