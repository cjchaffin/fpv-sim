// Local interoperability test. Called by verify.py after it has verified that
// the new virtual controller owns the requested IPv4 loopback listener.
import assert from 'node:assert/strict'
import { once } from 'node:events'

const port = Number(process.env.FPV_TEST_LOOPBACK_PORT)
assert(Number.isInteger(port) && port > 1023 && port < 65536)
const timer = setTimeout(() => {
  console.error('Timeout waiting for virtual MSP')
  process.exit(2)
}, 12000)
const ws = new WebSocket('ws://127.0.0.1:' + port)
ws.binaryType = 'arraybuffer'
let bytes = Buffer.alloc(0)
let pending = null
const checksum = buf => buf.reduce((a, b) => a ^ b, 0)
ws.addEventListener('message', ({data}) => {
  bytes = Buffer.concat([bytes, Buffer.from(data)])
  while (bytes.length >= 6) {
    assert.equal(bytes.subarray(0, 3).toString(), '$M>')
    const jumbo = bytes[3] === 255
    if (jumbo && bytes.length < 8) return
    const offset = jumbo ? 7 : 5
    const end = offset + (jumbo ? bytes.readUInt16LE(5) : bytes[3])
    if (bytes.length <= end) return
    assert.equal(checksum(bytes.subarray(3, end)), bytes[end])
    assert.equal(bytes[4], pending.cmd)
    pending.resolve(Buffer.from(bytes.subarray(offset, end)))
    pending = null
    bytes = bytes.subarray(end + 1)
  }
})
function request(cmd, data = []) {
  const frame = Buffer.from([data.length, cmd, ...data])
  return new Promise(resolve => {
    assert.equal(pending, null)
    pending = {cmd, resolve}
    ws.send(Buffer.concat([Buffer.from('$M<'), frame, Buffer.from([checksum(frame)])]))
  })
}

await once(ws, 'open')
const api = await request(1)
const variant = (await request(2)).toString()
const version = await request(3)
const info = await request(4)
const target = info.subarray(9, 9 + info[8]).toString()
console.log('Virtual MSP', variant, version.subarray(4).toString(), 'API', api[1] + '.' + api[2], 'target', target)
assert.deepEqual([...api], [0,1,47])
assert.equal(variant, 'BTFL')
assert.deepEqual([...version.subarray(0, 3)], [25,12,0])
assert.equal(target.toLowerCase(), 'simitl')
const attitude = await request(108)
const angles = [0, 2, 4].map(i => attitude.readInt16LE(i))
const analog = await request(110)
console.log('MSP orientation', angles, 'pack', analog.readUInt16LE(7) / 100, 'V')
assert.deepEqual(angles, [200, 150, 35])
assert.equal(analog.readUInt16LE(7), 2520)
assert.equal(analog.readUInt16LE(1), 233)
assert.equal(analog.readInt16LE(5), 1234)
const rates = await request(111)
assert.equal(rates[22], 3)
const osd = await request(84)
const original = rates[2]
const isHd = osd[1] === 3
assert.equal(Number(isHd), Number(process.env.FPV_TEST_HD))
assert.equal(original, isHd ? 81 : 70)
const x = isHd ? 37 : 5
const y = isHd ? 17 : 3
const word = 2048 | (x & 31) | ((x & 32) << 5) | (y << 5)
const next = isHd ? 91 : 81
rates[2] = next
await request(204, rates)
await request(85, [1, word & 255, word >> 8, 1])
await request(250)
if (isHd) {
  // Simulate closing the browser as soon as the controller acknowledges Save.
  console.log('HD roll', next*10, 'deg/s, voltage cell', x, y, 'saved, disconnecting immediately')
  process.exit(0)
}
assert.equal((await request(111))[2], next)
assert.equal((await request(84)).readUInt16LE(12), word)
console.log(isHd ? 'HD' : 'Analog', 'roll', original*10, 'to', next*10, 'deg/s, voltage cell', x, y, 'saved')
ws.close(1000)
await once(ws, 'close')
clearTimeout(timer)
