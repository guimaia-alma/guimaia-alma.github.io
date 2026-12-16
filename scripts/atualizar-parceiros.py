# Atualiza foto e 3 ultimas publicacoes dos parceiros a partir do Instagram publico.
# Script simples, sem IA e sem custo: roda no GitHub Actions (gratis).
# Se o Instagram falhar para um parceiro, mantem o conteudo atual dele.
import json, re, sys, time, urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / 'parceiros'
CABECALHOS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Accept': '*/*',
    'Accept-Language': 'pt-BR,pt;q=0.9',
    'X-IG-App-ID': '936619743392459',
    'X-Requested-With': 'XMLHttpRequest',
}
def baixar(url, destino):
    req = urllib.request.Request(url, headers=CABECALHOS)
    with urllib.request.urlopen(req, timeout=25) as r:
        conteudo = r.read()
    if len(conteudo) < 500 or len(conteudo) > 3000000:
        raise ValueError('imagem com tamanho inesperado: %d bytes' % len(conteudo))
    if not (conteudo[:3] == b'\xff\xd8\xff' or conteudo[:8] == b'\x89PNG\r\n\x1a\n'):
        raise ValueError('arquivo baixado nao e JPEG nem PNG')
    if destino.exists() and destino.read_bytes() == conteudo:
        return False
    destino.write_bytes(conteudo)
    return True
def legenda_curta(texto):
    linhas = [l.strip() for l in (texto or '').splitlines() if l.strip()]
    leg = linhas[0] if linhas else ''
    leg = re.sub(r'\s+', ' ', leg)
    leg = re.sub(r',(?=\S)', ', ', leg)
    if len(leg) > 140:
        leg = leg[:137].rsplit(' ', 1)[0] + '…'
    if leg:
        leg = leg[0].upper() + leg[1:]
        if leg[-1] not in '.!?…':
            leg += '.'
    return leg
def buscar(parceiro):
    usuario = parceiro['instagram']
    url = 'https://www.instagram.com/api/v1/users/web_profile_info/?username=' + usuario
    req = urllib.request.Request(url, headers=CABECALHOS)
    with urllib.request.urlopen(req, timeout=25) as r:
        dados = json.loads(r.read().decode('utf-8'))
    user = dados['data']['user']
    foto_url = user.get('profile_pic_url_hd') or user['profile_pic_url']
    baixar(foto_url, PASTA / parceiro['foto'])
    posts = []
    arestas = user['edge_owner_to_timeline_media']['edges'][:3]
    for i, aresta in enumerate(arestas, 1):
        no = aresta['node']
        mini = '%s%d.jpg' % (parceiro['prefixo_posts'], i)
        baixar(no.get('display_url') or no['thumbnail_src'], PASTA / mini)
        legendas = no.get('edge_media_to_caption', {}).get('edges', [])
        texto = legendas[0]['node']['text'] if legendas else ''
        tipo = 'reel' if no.get('is_video') else 'p'
        data = datetime.fromtimestamp(no['taken_at_timestamp'], timezone(timedelta(hours=-3))).date().isoformat()
        posts.append({'link': 'https://www.instagram.com/%s/%s/%s/' % (usuario, tipo, no['shortcode']), 'miniatura': mini, 'legenda': legenda_curta(texto), 'data': data})
    return {'nome': parceiro['nome'], 'instagram': usuario, 'whatsapp': parceiro.get('whatsapp', ''), 'foto': parceiro['foto'], 'posts': posts}
def main():
    parceiros = json.loads((PASTA / 'parceiros.json').read_text(encoding='utf-8'))
    caminho = PASTA / 'dados.json'
    atual = {}
    if caminho.exists():
        try:
            atual = json.loads(caminho.read_text(encoding='utf-8'))
        except Exception:
            atual = {}
    anteriores = atual.get('parceiros', {})
    novos = {}
    for parceiro in parceiros:
        try:
            novos[parceiro['id']] = buscar(parceiro)
            print('ok:', parceiro['id'])
        except Exception as e:
            print('::warning::Instagram falhou para %s (%s); mantendo conteudo atual.' % (parceiro['id'], e))
            if parceiro['id'] in anteriores:
                novos[parceiro['id']] = anteriores[parceiro['id']]
        time.sleep(2)
    if novos == anteriores:
        print('sem mudancas em dados.json')
        return 0
    saida = {'atualizado_em': datetime.now(timezone(timedelta(hours=-3))).isoformat(timespec='seconds'), 'parceiros': novos}
    caminho.write_text(json.dumps(saida, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('dados.json atualizado')
    return 0
if __name__ == '__main__':
    sys.exit(main())
