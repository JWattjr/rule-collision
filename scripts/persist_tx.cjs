// Persist GenLayer CLI transaction hashes synchronously before receipt polling starts.
const fs = require("node:fs");
const originalLog = console.log.bind(console);
let expectingHashLine = false;

console.log = (...args) => {
  const message = args.map((value) => String(value)).join(" ");
  const marker = /(?:Deployment|Write) Transaction Hash:/.test(message);
  let hash = null;

  if (marker) {
    expectingHashLine = true;
  } else if (expectingHashLine) {
    hash = message.match(/0x[a-fA-F0-9]{64}/)?.[0] || null;
    expectingHashLine = false;
  }

  const logPath = process.env.RULE_COLLISION_TX_LOG;
  if (hash && logPath) {
    const entry = {
      step: process.env.RULE_COLLISION_STEP || "unspecified",
      tx_hash: hash,
      recorded_at_utc: new Date().toISOString(),
    };
    fs.appendFileSync(logPath, JSON.stringify(entry) + "\n", { encoding: "utf8" });
  }
  return originalLog(...args);
};

