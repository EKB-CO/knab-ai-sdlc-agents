// Stub for external hosts during the oracle stage: answers 200 {} to everything and logs each call as a JSON line.
// Canned answers: put a JSON file at ANSWERS (default /stub/answers.json) shaped { "METHOD /path": { status, body } }.
import fs from 'node:fs'
import http from 'node:http'

const port = Number(process.env.PORT ?? 8099)
const answersFile = process.env.ANSWERS ?? '/stub/answers.json'
let answers = {}
try {
  answers = JSON.parse(fs.readFileSync(answersFile, 'utf8'))
} catch {
  // no canned answers
}

http
  .createServer((request, response) => {
    const chunks = []
    request.on('data', (chunk) => chunks.push(chunk))
    request.on('end', () => {
      const path = (request.url ?? '/').split('?')[0]
      const canned = answers[`${request.method} ${path}`]
      console.log(
        JSON.stringify({ at: new Date().toISOString(), method: request.method, url: request.url, bytes: Buffer.concat(chunks).length }),
      )
      response.writeHead(canned?.status ?? 200, { 'content-type': 'application/json' })
      response.end(JSON.stringify(canned?.body ?? {}))
    })
  })
  .listen(port, '0.0.0.0')
