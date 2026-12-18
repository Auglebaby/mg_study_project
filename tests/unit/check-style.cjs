const fs = require('node:fs')
const assert = require('node:assert/strict')
function lint(source) {
  const aliases = [...source.matchAll(/\b(?:const|let|var)\s+([a-zA-Z_$])\s*=/g)]
  return aliases.filter(match => match[1] !== 'n').map(match => match[1])
}
assert.deepEqual(lint('const x = old; let s = x; const n = 1'), ['x','s'])
const source = fs.readFileSync(__dirname+'/../../web/visit.js','utf8')
assert.deepEqual(lint(source), [],'visitStep 中除既有计数字段 n 外，局部变量请使用有含义的名称')
console.log('Visit naming OK')
