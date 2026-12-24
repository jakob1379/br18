const fs = require("fs")
const path = require("path")

const [site, soegning, maerke] = process.argv.slice(2)
const mappe = path.resolve(site, "assets/javascripts/workers")
let modtag
global.self = { postMessage: (besked) => modtag(besked) }
const send = (besked) =>
  new Promise((resolve) => {
    modtag = resolve
    self.onmessage({ data: besked })
  })

async function main() {
  require(path.join(mappe, fs.readdirSync(mappe).find((fil) => /^search.*\.js$/.test(fil))))
  const data = JSON.parse(fs.readFileSync(path.join(site, "search.json"), "utf8"))
  const punkter = [...data.items]
  await send({ type: 0, data })
  const operands = maerke ? [{ type: "value", data: { field: "tags", value: maerke } }] : []
  const svar = await send({
    type: 2,
    data: {
      input: soegning,
      filter: {
        input: { type: "operator", data: { operator: "and", operands } },
        aggregation: { input: [{ type: "term", data: { field: "tags" } }] },
      },
    },
  })
  const traef = svar.data.items.map((punkt) => punkter[punkt.id ?? punkt.items[0].id])
  const maerker = Object.fromEntries(svar.data.aggregations[0].data.value.map(({ node }) => [node.value, node.count]))
  console.log(JSON.stringify({ traef, maerker }))
}

main()
