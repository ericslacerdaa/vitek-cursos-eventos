"""Gera a versão do HTML para colar num widget HTML do Elementor:
- sem topo/cabeçalho/rodapé/WhatsApp (o WordPress já tem)
- CSS isolado dentro de #vk-ev (não afeta o resto do site)
- imagens com endereço completo (GitHub Pages)"""
import re, sys
src, out, base = sys.argv[1], sys.argv[2], sys.argv[3]
h = open(src, encoding='utf-8').read()

css = re.search(r'<style>(.*?)</style>', h, re.S).group(1)
body = re.search(r'<body>(.*?)<script>', h, re.S).group(1)
js = re.search(r'<script>(.*?)</script>', h, re.S).group(1)

# ---------- HTML: só listagem, página do evento e lightbox
lista = re.search(r'(<main id="lista">.*?</main>)', body, re.S).group(1)
evento = '<main id="evento"></main>'
lb = re.search(r'(<div class="lb" id="lb">.*?</div>)', body, re.S).group(1)
html = f'{lista}\n{evento}\n{lb}'
html = html.replace('<main id="lista">', '<div id="lista">').replace('<main id="evento"></main>', '<div id="evento"></div>')
html = re.sub(r'</main>', '</div>', html)

# ---------- CSS isolado
css = re.sub(r'@font-face\{[^}]*\}', '', css)
def scope_sel(sel):
    sel = sel.strip()
    if not sel: return sel
    out = []
    for s in sel.split(','):
        s = s.strip()
        if s in (':root', 'html', 'body', '*'):
            out.append('#vk-ev' if s != '*' else '#vk-ev,#vk-ev *')
        elif s.startswith('body.ev-open'):
            out.append(s.replace('body.ev-open', '#vk-ev.ev-open'))
        elif s.startswith('html'):
            out.append(s.replace('html', '#vk-ev', 1))
        else:
            out.append('#vk-ev ' + s)
    return ','.join(out)

def scope_block(text):
    res, i = [], 0
    while i < len(text):
        if text.startswith('/*', i):
            j = text.index('*/', i) + 2; i = j; continue
        if text[i].isspace():
            i += 1; continue
        if text.startswith('@keyframes', i):
            depth, j = 0, text.index('{', i)
            while True:
                if text[j] == '{': depth += 1
                elif text[j] == '}':
                    depth -= 1
                    if depth == 0: break
                j += 1
            res.append(text[i:j+1]); i = j + 1; continue
        if text.startswith('@media', i):
            j = text.index('{', i); head = text[i:j]
            depth, k = 1, j + 1
            while depth:
                if text[k] == '{': depth += 1
                elif text[k] == '}': depth -= 1
                k += 1
            res.append(head + '{' + scope_block(text[j+1:k-1]) + '}'); i = k; continue
        j = text.index('{', i); k = text.index('}', j)
        res.append(scope_sel(text[i:j]) + '{' + text[j+1:k] + '}'); i = k + 1
    return '\n'.join(res)

css = scope_block(css)
# blindagem contra o tema (Hello Elementor / estilos globais): vem ANTES das regras da página
reset = '''html{overflow-x:clip}
#vk-ev h1,#vk-ev h2,#vk-ev h3,#vk-ev h4,#vk-ev h5,#vk-ev h6{color:inherit;font-family:"Noto Sans",sans-serif;text-transform:none;letter-spacing:normal;margin:0;padding:0;border:0;background:none;line-height:1.2}
#vk-ev img{border:0;box-shadow:none;border-radius:0;max-width:100%}
#vk-ev a{color:inherit;text-decoration:none;box-shadow:none}
#vk-ev button{font:inherit;text-transform:none;letter-spacing:normal;box-shadow:none;border-radius:0;min-height:0;width:auto}
#vk-ev button:hover,#vk-ev button:focus{background-color:transparent}
#vk-ev table{margin:0;border:0}#vk-ev table td,#vk-ev table th{border:0;background:none}
#vk-ev input,#vk-ev select,#vk-ev textarea{box-shadow:none;margin:0;max-width:100%}
#vk-ev figure{margin:0}#vk-ev ul,#vk-ev ol{margin:0}
'''
css = reset + css
css = css.replace('#vk-ev #vk-ev', '#vk-ev')
# html{scroll-behavior} não vale num div; garante herança de fonte/cores do bloco
css = css.replace('#vk-ev{scroll-behavior:smooth}', '')
css = css.replace('#vk-ev a{color:inherit;text-decoration:none}', '')
css += '\n#vk-ev{font-family:"Noto Sans",sans-serif;font-size:15px;line-height:25px;color:var(--text);background:#fff}\n#vk-ev h1,#vk-ev h2,#vk-ev h3,#vk-ev h4,#vk-ev h5{font-family:"Noto Sans",sans-serif;text-transform:none}\n#vk-ev .page-hero,#vk-ev .ev-hero{margin-top:0}\n/* ocupa a largura toda da tela, mesmo dentro de um container do Elementor */\n#vk-ev{width:100vw;max-width:100vw;margin-left:calc(50% - 50vw)!important;margin-right:0;position:relative}\n#vk-ev .check input{width:16px;height:16px;padding:0;flex:none;border-radius:3px}'

# ---------- JS
remove_blocks = [
    r'/\* ---------- cabeçalho fixo / menu mobile / reveal ---------- \*/\nfunction hdr\(\)\{.*?\}\naddEventListener\("scroll",hdr,\{passive:true\}\);\n\$\("#burger"\)\.onclick=.*?;\n',
    r'\$\("#yr"\)\.textContent=.*?;\n',
]
for pat in remove_blocks:
    js, n = re.subn(pat, '', js, flags=re.S)
    assert n == 1, pat
js = js.replace('let io;', '/* ---------- animação ao rolar ---------- */\nlet io;')
js = js.replace('  hdr(); observe();', '  observe();')
js = js.replace(' $("#menu").classList.remove("open");', '')
js = js.replace('document.body.classList', 'ROOT.classList')
js = js.replace('const $=s=>document.querySelector(s);', 'const ROOT=document.getElementById("vk-ev");\nconst $=s=>ROOT.querySelector(s);')
# rola até o topo do bloco (não da janela) ao abrir/voltar
js = js.replace('window.scrollTo(0,0);', 'ROOT.scrollIntoView();')
js = js.replace('window.scrollTo({top:0,behavior:"smooth"});', 'ROOT.scrollIntoView({behavior:"smooth"});')
js = js.replace('const h=ev.target.closest("[data-home]"); if(!h)return;', 'const h=ev.target.closest("#vk-ev [data-home]"); if(!h)return;')
js = js.replace('const f=ev.target.closest(".ph"); if(!f||!f.dataset.k)return;', 'const f=ev.target.closest("#vk-ev .ph"); if(!f||!f.dataset.k)return;')
js = js.replace('document.querySelectorAll(".reveal:not(.in)")', 'ROOT.querySelectorAll(".reveal:not(.in)")')
js = js.replace('history.replaceState(null,"",location.pathname)', 'history.replaceState(null,"",location.pathname+location.search)')
js = js.replace('history.pushState(null,"",location.pathname)', 'history.pushState(null,"",location.pathname+location.search)')
js = '(function(){\n' + js.strip() + '\n})();'

# ---------- imagens com URL completa
def absol(s): return re.sub(r'(["\'(`])assets/', r'\1' + base + 'assets/', s)
html, css, js = absol(html), absol(css), absol(js)
assert 'assets/' not in re.sub(re.escape(base) + 'assets/', '', html + css + js), 'sobrou caminho relativo'

doc = f'''<!-- =====================================================================
  VITEK · CURSOS E EVENTOS — versão para WordPress / Elementor
  Como usar: página nova > Editar com Elementor > widget "HTML" > colar TUDO.
  - Cabeçalho, menu e rodapé vêm do próprio site (não estão aqui).
  - Todo o estilo fica preso dentro de #vk-ev: não altera outras páginas.
  - Agenda, textos e fotos: editar no <script> (CURSOS, AGENDA, FOTOS).
  - Inscrições: preencher FORM_ENDPOINT no <script>.
  - Imagens: hoje vêm de {base}assets/ .
    Para usar a biblioteca de mídia do WordPress, troque esse endereço.
===================================================================== -->
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans:ital,wght@0,300;0,400;0,500;0,600;0,700;0,800;1,400&display=swap" rel="stylesheet">
<style>
{css}
</style>
<div id="vk-ev">
{html}
</div>
<script>
{js}
</script>
'''
open(out, 'w', encoding='utf-8').write(doc)
print('ok', len(doc)//1024, 'KB')
