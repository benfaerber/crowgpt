// One headerless square CSV on standard input. All output indices are zero-based.
const { readFileSync } = require("node:fs");
const order = require("./order.js");
try {
  const table = order.parse(readFileSync(0,"utf8"));
  const {visited,...result} = order.solve(table);
  console.log(JSON.stringify(result,null,2));
} catch (error) {
  console.error(error.message);
  process.exitCode=1;
}
