"""Post-process the mirrored site for static hosting (GitHub Pages).

- hide the Webflow badge
- replace Webflow form handling (dead without a Webflow plan) by a mailto to the secretariat
Usage: python3 -I tools/postprocess.py site
"""
import pathlib, sys

ROOT = pathlib.Path(sys.argv[1])
MARK = "<!-- caf-static -->"
HEAD = MARK + "<style>.w-webflow-badge{display:none!important}</style>"
BODY = """<script>
document.addEventListener('submit', function (e) {
  var form = e.target.closest('.w-form form');
  if (!form) return;
  e.preventDefault(); e.stopImmediatePropagation();
  var input = form.querySelector('input[type=email]');
  var email = input ? input.value : '';
  var subject = encodeURIComponent("Inscription à la lettre d'information");
  var body = encodeURIComponent("Bonjour,\\n\\nJe souhaite m'inscrire à la lettre d'information du Club Alpbach France avec l'adresse : " + email + "\\n\\nMerci !");
  window.location.href = 'mailto:secretariat@clubalpbachfrance.fr?subject=' + subject + '&body=' + body;
  var block = form.closest('.w-form');
  form.style.display = 'none';
  var done = block.querySelector('.w-form-done');
  if (done) { done.style.display = 'block'; done.innerHTML = "<div>Votre messagerie s'ouvre : il ne reste qu'à envoyer le mail. Merci !</div>"; }
}, true);
</script>"""

for f in ROOT.rglob("*.html"):
    if f.parts[len(ROOT.parts)] == "assets":
        continue
    html = f.read_text(encoding="utf-8")
    if MARK in html:
        continue
    html = html.replace("</head>", HEAD + "</head>", 1).replace("</body>", BODY + "</body>", 1)
    f.write_text(html, encoding="utf-8")
    print("patched", f.relative_to(ROOT))

(ROOT / "CNAME").write_text("www.clubalpbachfrance.fr\n")
(ROOT / ".nojekyll").write_text("")
