/**
 * pet-breed-crosswalk: любое написание породы → запись набора.
 *
 *   import { normalize } from "pet-breed-crosswalk";
 *   normalize("йорк", "dog");        // { id: "dog-yorkshire-terrier", kind: "breed", how: "alias" }
 *   normalize("Абиссинская");        // null — без вида неоднозначно (кошка и морская свинка)
 *
 * Порядок: точное название → народное написание → те же слова в другом порядке или с лишними словами →
 * опечатка в одну-две буквы. Совпало с записями разных пород — null (лучше ничего, чем догадка).
 * Без зависимостей; та же логика — в normalize.py, общие проверочные случаи — tests/normalize_*cases.json.
 */
import { readFileSync } from "node:fs";

const LOOKALIKE = { a: "а", c: "с", e: "е", o: "о", p: "р", x: "х", y: "у", k: "к", m: "м", t: "т" }; // латинские двойники в кириллическом слове
const SPECIES_WORDS = new Set(["кошка", "кошки", "кот", "собака", "собаки", "пес", "cat", "dog"]);
const ANY = new Set(["mix", "unknown"]); // служебные записи подходят любому виду
const cache = new WeakMap();
let defaultData = null;

/** Каноническая форма: NFKC, строчные, ё→е, латинские двойники в кириллических словах, знаки → пробел. */
export function canon(text) {
	const s = String(text ?? "").normalize("NFKC").toLowerCase().replace(/ё/g, "е");
	return s.split(/[^\p{L}\p{N}]+/u).filter(Boolean)
		.map((w) => (/[а-я]/.test(w) ? w.replace(/[aceopxykmt]/g, (ch) => LOOKALIKE[ch]) : w)).join(" ");
}

const strip = (c) => c.split(" ").filter((w) => w && !SPECIES_WORDS.has(w)).join(" ");

function index(data) {
	let idx = cache.get(data);
	if (idx) return idx;
	const byId = new Map(data.breeds.map((b) => [b.id, b]));
	const spell = new Map(); // canon → [[id, how]]
	for (const b of data.breeds) {
		let target = b;
		if (b.deprecated) {
			target = byId.get(b.replaced_by);
			if (!target) continue;
		}
		for (const [how, names] of [["exact", [b.name_ru, b.name_en, b.name_orig].filter(Boolean)], ["alias", [...(b.aliases_ru ?? []), ...(b.aliases_en ?? [])]]]) {
			for (const n of names) {
				const c = canon(n);
				for (const k of new Set([c, strip(c)])) {
					if (!k) continue;
					if (!spell.has(k)) spell.set(k, []);
					if (!spell.get(k).some(([i]) => i === target.id)) spell.get(k).push([target.id, how]);
				}
			}
		}
	}
	const glued = new Map(); // «буль терьер» = «бультерьер»: те же буквы без пробелов
	for (const [k, lst] of spell) {
		const g = k.replaceAll(" ", "");
		glued.set(g, [...(glued.get(g) ?? []), ...lst]);
	}
	idx = { byId, spell, glued, tokens: [...spell.keys()].map((k) => [new Set(k.split(" ")), k]) };
	cache.set(data, idx);
	return idx;
}

const fits = (rec, species) => species == null || rec.species === species || ANY.has(rec.kind);

/** Из совпавших [id, how] — единственная запись нужного вида. Ничью решает смысл: порода уточняет свою группу
 * («амстафф-терьер»), разновидность — свою породу, «метис» главнее породы («метис такса»). */
function one(idx, hits, species) {
	const best = new Map();
	for (const [i, how] of hits) if (fits(idx.byId.get(i), species) && (!best.has(i) || how === "exact")) best.set(i, how);
	let ids = [...best.keys()];
	if (ids.length > 1) {
		const recs = ids.map((i) => idx.byId.get(i));
		const parents = new Set(recs.map((r) => r.parent));
		const kids = recs.filter((r) => !parents.has(r.id) && !(r.members ?? []).some((m) => best.has(m)));
		const mix = recs.filter((r) => r.kind === "mix");
		if (kids.length) ids = kids.map((r) => r.id);
		if (mix.length) ids = mix.map((r) => r.id);
	}
	return ids.length === 1 ? [ids[0], best.get(ids[0])] : null;
}

/** Расстояние Дамерау — Левенштейна; больше limit — возвращает limit + 1. Считается по знакам Юникода. */
function dl(a, b, limit) {
	a = [...a];
	b = [...b];
	if (Math.abs(a.length - b.length) > limit) return limit + 1;
	let prev2 = null;
	let prev = Array.from({ length: b.length + 1 }, (_, j) => j);
	for (let i = 1; i <= a.length; i++) {
		const cur = [i];
		for (let j = 1; j <= b.length; j++) {
			const cost = a[i - 1] === b[j - 1] ? 0 : 1;
			cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost);
			if (prev2 && i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) cur[j] = Math.min(cur[j], prev2[j - 2] + 1);
		}
		if (Math.min(...cur) > limit) return limit + 1;
		prev2 = prev;
		prev = cur;
	}
	return prev[b.length];
}

const limitOf = (n) => (n < 5 ? 0 : n <= 8 ? 1 : 2);

/** Слов поровну — опечатка должна быть мелкой в каждом слове: «озёрный терьер» — не «чёрный терьер». */
function wordsClose(a, b) {
	a = a.split(" ");
	b = b.split(" ");
	return a.length !== b.length || a.every((x, i) => dl(x, b[i], 2) <= Math.max(1, limitOf([...x].length)));
}

/** Написание → { id, kind, how } или null. how: exact | alias | tokens | fuzzy | empty. */
export function normalize(text, species = null, data = null) {
	if (!data) {
		defaultData ??= JSON.parse(readFileSync(new URL("./data/breeds.json", import.meta.url), "utf8"));
		data = defaultData;
	}
	const idx = index(data);
	const out = (i, how) => ({ id: i, kind: idx.byId.get(i).kind, how });

	const c = canon(text);
	if (!c || /^\d+$/.test(c)) return idx.byId.has("unknown") ? out("unknown", "empty") : null;
	const s = strip(c);
	const variants = s && s !== c ? [c, s] : [c];
	for (const v of variants) { // 1–2. точное название, народное написание
		const hits = idx.spell.get(v) ?? [];
		const hit = one(idx, hits, species);
		if (hit) return out(...hit);
		if (hits.some(([i]) => fits(idx.byId.get(i), species))) return null; // совпало с несколькими породами — не гадаем
	}
	const last = variants[variants.length - 1];
	const whole = one(idx, idx.glued.get(last.replaceAll(" ", "")) ?? [], species);
	if (whole) return out(whole[0], "tokens");
	const q = new Set(last.split(" ")); // 3. те же слова в другом порядке или с лишними словами
	let bestN = 0;
	let hits = [];
	for (const [toks, k] of idx.tokens) {
		if (toks.size < bestN || ![...toks].every((t) => q.has(t))) continue;
		const fit = idx.spell.get(k).filter(([i]) => fits(idx.byId.get(i), species));
		if (!fit.length) continue;
		if (toks.size > bestN) {
			bestN = toks.size;
			hits = [];
		}
		hits.push(...fit);
	}
	let group = null;
	if (hits.length) {
		const hit = one(idx, hits, species);
		if (!hit || idx.byId.get(hit[0]).kind !== "group") return hit ? out(hit[0], "tokens") : null;
		group = out(hit[0], "tokens"); // «ёркширский терьер»: сначала опечатка, потом общее слово «терьер»
	}
	const limit = limitOf([...last].length); // 4. опечатка: одна буква для 5–8 знаков, две — от 9
	if (limit) {
		let bestD = limit + 1;
		let found = new Set();
		for (const [k, lst] of idx.spell) {
			const d = dl(last, k, Math.min(limit, bestD));
			if (d > limit || d > bestD || !wordsClose(last, k)) continue;
			const ids = lst.filter(([i]) => fits(idx.byId.get(i), species)).map(([i]) => i);
			if (!ids.length) continue;
			if (d < bestD) {
				bestD = d;
				found = new Set();
			}
			for (const i of ids) found.add(i);
		}
		if (found.size === 1) return out([...found][0], "fuzzy");
	}
	return group;
}
