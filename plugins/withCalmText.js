/* global __dirname */
const { withDangerousMod, withPodfileProperties } = require('expo/config-plugins');
const fs = require('fs'), path = require('path');

const PATCH = path.join(__dirname, 'calm-text', 'react-native-0.88.1.patch'), FOR = '0.88.1';

/** the parts of the patch: which file, and what is there before and after */
function parts() {
  return fs.readFileSync(PATCH, 'utf8').replace(/\r\n/g, '\n').split(/^diff --git /m).slice(1).map(p => {
    const file = p.match(/^\+\+\+ b\/(.+)$/m)[1];
    const hunks = p.split(/^@@ .*$/m).slice(1).map(h => {
      const l = h.replace(/^\n/, '').replace(/\n$/, '').split('\n').filter(x => !x.startsWith('\\'));
      return { was: l.filter(x => x[0] !== '+').map(x => x.slice(1)).join('\n'), now: l.filter(x => x[0] !== '-').map(x => x.slice(1)).join('\n') };
    });
    return { file, hunks };
  });
}
/** puts the repair into node_modules. Again and again is fine; anything it does not know stops the build */
function repair(root) {
  const rn = path.dirname(require.resolve('react-native/package.json', { paths: [root] })), v = JSON.parse(fs.readFileSync(path.join(rn, 'package.json'), 'utf8')).version;
  if (v !== FOR) throw new Error(`withCalmText: made for react-native ${FOR}, this is ${v}. Look whether it has the repair already (react/react-native 60891).`);
  for (const { file, hunks } of parts()) {
    const f = path.join(rn, file.replace(/^node_modules\/react-native\//, '')); let s = fs.readFileSync(f, 'utf8').replace(/\r\n/g, '\n');
    for (const h of hunks) {
      if (s.includes(h.now)) continue;
      if (s.split(h.was).length !== 2) throw new Error(`withCalmText: ${file} is not the one the repair was made for`);
      s = s.replace(h.was, () => h.now);
    }
    fs.writeFileSync(f, s);
  }
  return rn;
}

module.exports = config => withDangerousMod(withPodfileProperties(config, c => { c.modResults['ios.buildReactNativeFromSource'] = 'true'; return c; }),
  ['ios', async c => { repair(c.modRequest.projectRoot); return c; }]);
module.exports.repair = repair;
module.exports.parts = parts;
