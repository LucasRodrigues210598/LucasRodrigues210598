"""Gera os SVGs animados do perfil com dados públicos do GitHub.

Uso: GITHUB_TOKEN=... python scripts/gerar_painel.py
     python scripts/gerar_painel.py dados.json   (usa dados locais)
"""
import json
import os
import sys
import urllib.request
from datetime import date
from html import escape
from pathlib import Path

USUARIO = "LucasRodrigues210598"
SAIDA = Path(__file__).resolve().parent.parent / "assets"
FONTE = "ui-monospace,SFMono-Regular,Consolas,'Liberation Mono',monospace"
NIVEIS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
          "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
VERDES = ["#1b2430", "#1f6b41", "#2b9a56", "#3fc471", "#7ef0a2"]
CORES = {"Python": "#5b9bd5", "HTML": "#f0744a", "JavaScript": "#f2d94e",
         "TypeScript": "#3f8fe0", "CSS": "#a277e8"}
MESES = "Jan Fev Mar Abr Mai Jun Jul Ago Set Out Nov Dez".split()
CONSULTA = """query($u:String!){user(login:$u){
 repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){nodes{
  name languages(first:20){edges{size node{name}}}}}
 contributionsCollection{contributionCalendar{totalContributions
  weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}"""


def buscar():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": CONSULTA, "variables": {"u": USUARIO}}).encode(),
        headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        resp = json.load(r)
    if resp.get("errors"):
        sys.exit(f"Erro na API do GitHub: {resp['errors']}")
    u = resp["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    langs = {}
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    return {
        "total": cal["totalContributions"],
        "projetos": sum(r["name"] != USUARIO for r in u["repositories"]["nodes"]),
        "linguagens": langs,
        "semanas": [[[d["date"], d["weekday"], d["contributionCount"],
                      NIVEIS[d["contributionLevel"]]] for d in s["contributionDays"]]
                    for s in cal["weeks"]],
    }


def moldura(altura, titulo, descricao, estilo, corpo):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 {altura}" width="840" height="{altura}" role="img" aria-labelledby="t d">
<title id="t">{escape(titulo)}</title><desc id="d">{escape(descricao)}</desc>
<style>
text{{font-family:{FONTE};fill:#d5dee8}}
.s{{fill:#94a3b5}}.a{{fill:#ffb454}}
{estilo}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.f{{opacity:0}}}}
</style>
<rect x=".5" y=".5" width="839" height="{altura - 1}" rx="10" fill="#0f1620" stroke="#2a3644"/>
{corpo}
</svg>
"""


def painel(d):
    dias = [x for s in d["semanas"] for x in s]
    ativos = sum(x[2] > 0 for x in dias)
    recorde = max(x[2] for x in dias)
    ciclo, varre = 9, 0.7
    passo, x0, y0 = 14.4, 38, 186
    n = len(d["semanas"])
    largura = n * passo
    c = ['<text x="38" y="46" font-size="18"><tspan class="a">$</tspan> scan --perfil lucas</text>',
         '<rect class="cur" x="282" y="31" width="10" height="19" fill="#ffb454"/>']
    numeros = [(d["total"], "contribuições no ano"), (ativos, "dias ativos"),
               (recorde, "recorde em um dia"), (d["projetos"], "projetos públicos")]
    for i, (v, rot) in enumerate(numeros):
        x = [38, 268, 438, 638][i]
        c.append(f'<g class="n" style="animation-delay:{.3 + i * .2:.1f}s">'
                 f'<text x="{x}" y="106" font-size="36" font-weight="700">{v}</text>'
                 f'<text class="s" x="{x}" y="130" font-size="14">{rot}</text></g>')
    mes, ultimo = None, -9
    for i, s in enumerate(d["semanas"]):
        m = int(s[0][0][5:7])
        if m != mes and i - ultimo >= 3 and i < n - 1:
            c.append(f'<text class="s" x="{x0 + i * passo:.1f}" y="{y0 - 10}" font-size="13">{MESES[m - 1]}</text>')
            ultimo = i
        mes = m
        for dt, dia, qtd, nivel in s:
            x, y = x0 + i * passo, y0 + dia * passo
            r = f'x="{x:.1f}" y="{y:.1f}" width="11.4" height="11.4" rx="2.5"'
            c.append(f'<rect {r} fill="{VERDES[nivel]}"/>')
            if nivel:
                atraso = (i + .5) / n * ciclo * varre
                c.append(f'<rect class="f" {r} fill="#fff3dc" stroke="#ffb454" stroke-width="2" '
                         f'style="animation-delay:{atraso:.2f}s"/>')
    c.append(f'<g class="b"><rect x="{x0 - 46}" y="{y0 - 4}" width="46" height="{7 * passo + 5:.0f}" fill="url(#g)"/>'
             f'<rect x="{x0 - 2}" y="{y0 - 6}" width="2.5" height="{7 * passo + 9:.0f}" rx="1" fill="#ffb454"/></g>')
    hoje = date.fromisoformat(dias[-1][0]).strftime("%d/%m/%Y")
    c.append(f'<text class="s" x="38" y="322" font-size="14">Dados públicos do GitHub, atualizados em {hoje}</text>')
    estilo = f"""@keyframes varre{{0%{{transform:translateX(0);opacity:1}}{varre:.0%}{{transform:translateX({largura:.0f}px);opacity:1}}{varre + .04:.0%},100%{{transform:translateX({largura:.0f}px);opacity:0}}}}
@keyframes acha{{0%{{opacity:1}}22%,100%{{opacity:0}}}}
@keyframes sobe{{from{{opacity:0;transform:translateY(10px)}}}}
@keyframes pisca{{50%{{opacity:0}}}}
.b{{animation:varre {ciclo}s linear infinite}}.f{{opacity:0;animation:acha {ciclo}s ease-out infinite}}
.n{{animation:sobe .6s ease-out backwards}}.cur{{animation:pisca 1.1s steps(1) infinite}}
@media (prefers-reduced-motion:reduce){{.b{{opacity:0}}}}"""
    corpo = ('<defs><linearGradient id="g"><stop stop-color="#ffb454" stop-opacity="0"/>'
             '<stop offset="1" stop-color="#ffb454" stop-opacity=".35"/></linearGradient></defs>\n' + "\n".join(c))
    return moldura(344, "Estatísticas do GitHub de Lucas Rodrigues",
                   "; ".join(f"{v} {r}" for v, r in numeros), estilo, corpo)


def linguagens(d):
    total = sum(d["linguagens"].values()) or 1
    itens = sorted(d["linguagens"].items(), key=lambda x: -x[1])[:5]
    maior = itens[0][1] if itens else 1
    c, desc = [], []
    for i, (nome, tam) in enumerate(itens):
        y = 28 + i * 40
        pct = f"{tam / total * 100:.1f}".replace(".", ",") + "%"
        desc.append(f"{nome} {pct}")
        c.append(f'<text x="38" y="{y + 16}" font-size="16">{escape(nome)}</text>'
                 f'<rect x="190" y="{y + 3}" width="520" height="14" rx="4" fill="#1b2430"/>'
                 f'<rect class="l" x="190" y="{y + 3}" width="{max(4, 520 * tam / maior):.1f}" height="14" rx="4" '
                 f'fill="{CORES.get(nome, "#94a3b5")}" style="animation-delay:{i * .15:.2f}s"/>'
                 f'<text x="802" y="{y + 16}" font-size="16" text-anchor="end">{pct}</text>')
    estilo = ("@keyframes cresce{from{transform:scaleX(0)}}"
              ".l{transform-origin:190px 0;animation:cresce 1s cubic-bezier(.2,.8,.2,1) backwards}")
    return moldura(36 + len(itens) * 40, "Linguagens nos projetos públicos", ", ".join(desc), estilo, "\n".join(c))


if __name__ == "__main__":
    dados = json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else buscar()
    SAIDA.mkdir(exist_ok=True)
    (SAIDA / "painel.svg").write_text(painel(dados), encoding="utf-8")
    (SAIDA / "linguagens.svg").write_text(linguagens(dados), encoding="utf-8")
