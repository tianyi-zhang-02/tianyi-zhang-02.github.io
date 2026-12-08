// Turns TeX into MathML for build.py: reads [[tex, display], ...] as JSON on stdin and writes the MathML
// strings back as a JSON array. MathML only (no KaTeX HTML), so the pages need no script, stylesheet
// or font from KaTeX, and nothing breaks the site's style-src 'self' policy. KaTeX 0.16 (MIT) is
// vendored beside this file.
const katex = require('./vendor/katex.min.js');
let input = '';
process.stdin.on('data', chunk => { input += chunk; });
process.stdin.on('end', () => {
  const out = JSON.parse(input).map(([tex, display]) =>
    katex.renderToString(tex, { displayMode: display, output: 'mathml', throwOnError: false, strict: 'ignore' }));
  process.stdout.write(JSON.stringify(out));
});
