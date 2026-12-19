# /// script
# dependencies = ["Markdown==3.8.2"]
# ///
from html import escape
from pathlib import Path
import shutil
import sys

import markdown

ROOT = Path(__file__).resolve().parents[1]
PAGES = {
    'README.md': ('overview', '实验总览'),
    'site/muse-qwen.html': ('muse-qwen', 'Qwen4 × Muse 专栏'),
    'COMPARISON.md': ('comparison', '路线怎么选'),
    'BENCHMARKS.md': ('benchmarks', '指标与历史记录'),
    'MODEL.md': ('model', '模型与权重'),
    'QUANTIZATION.md': ('quantization', '量化质量'),
    'DEPLOYMENT.md': ('deployment', '部署与 Pi'),
    'TROUBLESHOOTING.md': ('troubleshooting', '故障排查'),
    'vision-benchmark/vision-report.md': ('vision', '视觉基准'),
}


def render(path):
    if path == 'site/muse-qwen.html':
        return (ROOT / path).read_text(encoding='utf-8')
    source = (ROOT / path).read_text(encoding='utf-8')
    if path == 'vision-benchmark/vision-report.md':
        source = source.replace('(images/', '(vision-benchmark/images/')
    for name, (anchor, _) in PAGES.items():
        source = source.replace(f']({name})', f'](#{anchor})')
    lines = source.splitlines()
    in_fence = False
    for index, line in enumerate(lines):
        if line.startswith(chr(96) * 3):
            in_fence = not in_fence
        elif not in_fence and line.startswith('#'):
            lines[index] = '#' + line
    body = markdown.markdown(chr(10).join(lines), extensions=["tables", "fenced_code", "toc"])

    body = body.replace('<table>', '<div class="table-scroll" role="region" aria-label="实验数据表" tabindex="0"><table>')
    body = body.replace('</table>', '</table></div>')
    if path == 'vision-benchmark/vision-report.md':
        import re
        pattern = r'<h[34](?: id="[^"]*")?>(.*?)</h[34]>\s*<p><img alt="(.*?)" src="(.*?)" /></p>'
        def card(match):
            title, alt, src = match.groups()
            return f'<figure class="vision-card"><button class="vision-thumb" type="button" data-full="{src}" aria-label="点击查看{title}大图"><img loading="lazy" alt="{alt}" src="{src}" /></button><figcaption><strong>{title}</strong><span>点击查看大图</span></figcaption></figure>'
        body = re.sub(pattern, card, body)
        body = body.replace('src="images/', 'src="vision-benchmark/images/')
        body = body.replace('data-full=' + chr(34) + 'images/', 'data-full=' + chr(34) + 'vision-benchmark/images/')
    return body


def main():
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'site' / 'dist'
    output.mkdir(parents=True, exist_ok=True)
    nav = ''.join(f'<a href="#{anchor}">{escape(label)}</a>' for anchor, label in PAGES.values())
    sections = ''.join(f'<section class="doc" id="{anchor}">{render(path)}</section>' for path, (anchor, _) in PAGES.items())
    template = (ROOT / 'site' / 'index.template.html').read_text(encoding='utf-8')
    (output / 'index.html').write_text(template.replace('{{NAV}}', nav).replace('{{DOCS}}', sections), encoding='utf-8')
    shutil.copyfile(ROOT / 'site' / 'styles.css', output / 'styles.css')
    public_images = output / 'vision-benchmark' / 'images'
    public_images.mkdir(parents=True, exist_ok=True)
    for image in (ROOT / 'vision-benchmark' / 'images').glob('*.jpg'):
        shutil.copyfile(image, public_images / image.name)


if __name__ == '__main__':
    main()
