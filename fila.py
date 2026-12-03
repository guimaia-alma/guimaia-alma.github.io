# Caderno da Alma: textos vindos da planilha "Caderno da Alma — fila de textos" (Google Sheets publicada como CSV).
# Só entram linhas com status "publicar". O build normal decide a hora: cada texto aparece quando chega a data/hora dele.
# Corpo em formato simples: parágrafos separados por linha em branco; "## " subtítulo; "> " destaque; "- " item de lista.
# FAQ: uma pergunta por linha, no formato  Pergunta? || Resposta.
import csv, io, re, unicodedata, urllib.request

def _slug(t):
    t = unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:70]

def _corpo(txt):
    body, lista = [], []
    for bloco in re.split(r"\n\s*\n", txt.replace("\r", "").strip()):
        linhas = [l.strip() for l in bloco.split("\n") if l.strip()]
        if not linhas:
            continue
        if all(l.startswith("- ") for l in linhas):
            body.append(("ul", [l[2:].strip() for l in linhas]))
        elif linhas[0].startswith("## "):
            body.append(("h2", linhas[0][3:].strip()))
            if linhas[1:]:
                body.append(("p", " ".join(linhas[1:])))
        elif linhas[0].startswith("> "):
            body.append(("q", " ".join(l.lstrip("> ").strip() for l in linhas)))
        else:
            body.append(("p", " ".join(linhas)))
    return body

def carregar(url, existentes=()):
    if not url:
        return []
    try:
        dados = urllib.request.urlopen(url, timeout=30).read().decode("utf-8")
    except Exception as ex:
        print("fila: planilha indisponível, seguindo só com posts.py:", ex)
        return []
    vistos, posts = set(existentes), []
    for r in csv.DictReader(io.StringIO(dados)):
        r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
        if r.get("status", "").lower() != "publicar" or not r.get("title") or not r.get("corpo"):
            continue
        try:
            d, m, a = r["date"].split("/") if "/" in r["date"] else (None, None, None)
            date = f"{a}-{int(m):02d}-{int(d):02d}" if a else r["date"]
            time = (r.get("time") or "07:30")[:5].zfill(5)
        except Exception:
            print("fila: data inválida, pulando:", r.get("title"))
            continue
        slug = r.get("slug") or _slug(r["title"])
        if slug in vistos:
            continue
        vistos.add(slug)
        faq = []
        for l in r.get("faq", "").split("\n"):
            if "||" in l:
                q, a2 = l.split("||", 1)
                faq.append((q.strip(), a2.strip()))
        posts.append(dict(slug=slug, date=date, time=time, title=r["title"],
                          lead=r.get("lead", ""), description=r.get("description") or r.get("lead", ""),
                          tags=[t.strip() for t in r.get("tags", "").split(",") if t.strip()],
                          body=_corpo(r["corpo"]), faq=faq))
    print(f"fila: {len(posts)} texto(s) da planilha")
    return posts
