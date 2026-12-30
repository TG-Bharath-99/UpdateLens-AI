import assert from "node:assert/strict";
import { duration, display } from "./format.mjs";
assert.equal(display(0, "%"), "0%");
assert.equal(display(null), "Unavailable");
assert.equal(display(false), "No");
assert.equal(duration(3721), "1h 2m");
console.log("4 formatting checks passed");
