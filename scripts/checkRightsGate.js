// scripts/checkRightsGate.js
const fs = require("fs");
const path = require("path");

const gatePath = path.join(__dirname, "..", "rights_gate.json");

function main() {
  if (!fs.existsSync(gatePath)) {
    console.error(
      'Rights gate not cleared. Run: python scripts/stage8_rights_gate.py --clear "<reason>"'
    );
    process.exit(1);
  }

  const gate = JSON.parse(fs.readFileSync(gatePath, "utf-8"));
  if (gate.cleared !== true) {
    console.error(
      'Rights gate not cleared. Run: python scripts/stage8_rights_gate.py --clear "<reason>"'
    );
    process.exit(1);
  }

  console.log(`Rights gate cleared at ${gate.timestamp}: ${gate.note}`);
  process.exit(0);
}

main();
