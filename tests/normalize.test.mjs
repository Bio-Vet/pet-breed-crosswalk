import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
import { canon, normalize } from "../normalize.mjs";

const read = (p) => JSON.parse(readFileSync(new URL(p, import.meta.url), "utf8"));
const MINI = read("./fixtures/mini_breeds.json");
const CORE = read("./normalize_core_cases.json");

test("canon", () => {
	assert.equal(canon("  Йоркширский   ТЕРЬЕР "), "йоркширский терьер");
	assert.equal(canon("Ёж «ушастый»"), "еж ушастый");
	assert.equal(canon("Мейн-кун"), "мейн кун");
	assert.equal(canon("Чихуахуa"), "чихуахуа");
	assert.equal(canon("Labrador"), "labrador");
	assert.equal(canon(null), "");
	assert.equal(canon("б/п"), "б п");
});

test("общие случаи — тот же результат, что у normalize.py", () => {
	const bad = [];
	for (const c of CORE) {
		const r = normalize(c.text, c.species, MINI);
		if ((r ? r.id : null) !== c.id || (c.id && c.how && r.how !== c.how)) bad.push([c.text, c.species, c.id, c.how, r]);
	}
	assert.deepEqual(bad, []);
});

test("форма результата", () => {
	assert.deepEqual(normalize("йорк", "dog", MINI), { id: "dog-yorkshire-terrier", kind: "breed", how: "alias" });
});

const REAL = new URL("./normalize_cases.json", import.meta.url);
test("случаи на настоящих данных", { skip: !existsSync(REAL) || !existsSync(new URL("../data/breeds.json", import.meta.url)) }, () => {
	const bad = [];
	for (const c of read("./normalize_cases.json")) {
		const r = normalize(c.text, c.species);
		if ((r ? r.id : null) !== c.id) bad.push([c.text, c.species, c.id, r]);
	}
	assert.deepEqual(bad, []);
});
