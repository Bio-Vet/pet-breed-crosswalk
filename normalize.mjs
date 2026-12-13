/**
 * pet-breed-crosswalk: любое написание породы → запись набора.
 *
 *   import { normalize } from "pet-breed-crosswalk";
 *   normalize("йорк", "dog");        // { id: "dog-yorkshire-terrier", kind: "breed", how: "alias" }
 *   normalize("Абиссинская");        // null — без вида неоднозначно (кошка и морская свинка)
 *
 * Порядок: точное название → народное написание → «метис …» → те же слова в другом порядке или слитно → опечатка в одну-две
 * буквы → порода по части слов (partial: остальные слова не распознаны, смотреть глазами).
 * Подходит нескольким породам — null: лучше ничего, чем чужая порода.
 * Без зависимостей; та же логика — в normalize.py, общие проверочные случаи — tests/normalize_*cases.json.
 */
import { readFileSync } from "node:fs";

const LOOKALIKE = { a: "а", c: "с", e: "е", o: "о", p: "р", x: "х", y: "у", k: "к", m: "м", t: "т" }; // латинские двойники в кириллическом слове
const SPECIES_WORDS = new Set(["кошка", "кошки", "кот", "собака", "собаки", "пес", "cat", "dog"]);
const ANY = new Set(["mix", "unknown"]); // служебные записи подходят любому виду
const RARE = new Set(["extinct", "experimental", "unrecognized"]); // такие записи находятся только по своему полному названию
const MIX_WORDS = new Set(("метис метиска метисы помесь помеси беспородная беспородный беспородное дворняга дворняги дворняжка микс полукровка " +
	"mix mixed cross crossbreed crossbred mongrel mutt").split(" ")); // одно такое слово в строке — уже не чистая порода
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
				// «кошка», «dog» снимаются только у собак и кошек: у «Cat snake» и «Raccoon dog» это часть названия
				for (const k of new Set(target.species === "dog" || target.species === "cat" ? [c, strip(c)] : [c])) {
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
	// опечатка и часть слов ищутся среди обычных пород: вымершая однофамилица не должна ни находиться по ошибке, ни мешать
	const common = new Map([...spell].map(([k, lst]) => [k, lst.filter(([i]) => !RARE.has(byId.get(i).status))]).filter(([, lst]) => lst.length));
	const tokens = (m) => [...m.keys()].map((k) => [new Set(k.split(" ")), k]);
	idx = { byId, spell, glued, tokens: tokens(spell), common, commonTokens: tokens(common) };
	cache.set(data, idx);
	return idx;
}

const fits = (rec, species) => species == null || rec.species === species || ANY.has(rec.kind);

/** Из совпавших [id, how] — единственная запись нужного вида. Ничью решает смысл: порода уточняет свою группу
 * («амстафф-терьер»), разновидность — свою породу, «домашняя крыса» — крыса, а не беспородная. */
function one(idx, hits, species) {
	const best = new Map();
	for (const [i, how] of hits) if (fits(idx.byId.get(i), species) && (!best.has(i) || how === "exact")) best.set(i, how);
	let ids = [...best.keys()];
	if (ids.length > 1) {
		const recs = ids.map((i) => idx.byId.get(i));
		const parents = new Set(recs.map((r) => r.parent));
		const kids = recs.filter((r) => !parents.has(r.id) && !(r.members ?? []).some((m) => best.has(m)));
		if (kids.length) ids = kids.map((r) => r.id);
		const pure = ids.filter((i) => idx.byId.get(i).kind !== "mix");
		if (pure.length) ids = pure;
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

const subset = (a, b) => [...a].every((t) => b.has(t));

/** «Munchkin Longhair» → munchkin; у балинеза из «Siamese Longhair» → siamese: длина шерсти породу не меняет. */
const coatless = (r) => new Set([r.name_en, ...(r.aliases_en ?? [])].filter(Boolean).map((n) => canon(n).replace(/ (longhair|shorthair)$/, "")));

/** Одна порода, её разновидность, та же порода с другой шерстью или группа, в которую она входит: в одной строке они не спорят. */
function kin(idx, x, y) {
	const a = idx.byId.get(x);
	const b = idx.byId.get(y);
	const names = coatless(b);
	return x === y || [...coatless(a)].some((n) => names.has(n)) || a.parent === y || b.parent === x || (a.members ?? []).includes(y) || (b.members ?? []).includes(x);
}

/** Порода по части слов: самое длинное написание набора, все слова которого есть в строке. null — если так подходит и другая порода:
 * «бельгийский мастиф» (мастифов много), «немецкая овчарка + хаски» (пород две). */
function partial(idx, q, species) {
	let bestN = 0;
	let keys = [];
	for (const [toks, k] of idx.commonTokens) {
		if (toks.size < bestN || !subset(toks, q) || !idx.common.get(k).some(([i]) => fits(idx.byId.get(i), species))) continue;
		if (toks.size > bestN) {
			bestN = toks.size;
			keys = [];
		}
		keys.push([toks, k]);
	}
	const hit = one(idx, keys.flatMap(([, k]) => idx.common.get(k)), species);
	if (!hit || ["group", "mix"].includes(idx.byId.get(hit[0]).kind)) return hit && hit[0];
	const used = keys.filter(([, k]) => idx.common.get(k).some(([i]) => i === hit[0])).map(([t]) => t);
	const rest = new Set([...q].filter((w) => !used.some((t) => t.has(w))));
	const kids = new Set();
	for (const [toks, k] of idx.commonTokens) {
		const inRest = subset(toks, rest);
		if (!inRest && !used.some((t) => toks.size > t.size && subset(t, toks))) continue;
		for (const [i] of idx.common.get(k)) {
			const r = idx.byId.get(i);
			if (fits(r, species) && ["breed", "variety", "designer"].includes(r.kind) && !kin(idx, hit[0], i)) return null;
			if (inRest && r.parent === hit[0]) kids.add(i); // «бельгийская овчарка малинуа» — разновидность, а не порода целиком
		}
	}
	return kids.size === 1 ? [...kids][0] : hit[0];
}

/** Написание → { id, kind, how } или null. how: exact | alias | tokens | fuzzy | partial | empty. */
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
	const q = new Set(last.split(" "));
	if ([...q].some((w) => MIX_WORDS.has(w))) { // 3. «метис немецкая овчарка», «Labrador mix» — помесь, а не порода
		const mix = data.breeds.find((b) => b.kind === "mix");
		return mix ? out(mix.id, "tokens") : null;
	}
	const same = idx.tokens.filter(([toks]) => toks.size === q.size && subset(toks, q)).flatMap(([, k]) => idx.spell.get(k));
	const whole = one(idx, idx.glued.get(last.replaceAll(" ", "")) ?? [], species) ?? one(idx, same, species);
	if (whole) return out(whole[0], "tokens"); // 4. те же слова слитно или в другом порядке
	// 5. опечатка: одна буква для 5–8 знаков, две — от 9. Раньше, чем часть слов: «французкий бульдог» — не просто «бульдог»
	const limit = limitOf([...last].length);
	if (limit) {
		let bestD = limit + 1;
		let found = new Set();
		for (const [k, lst] of idx.common) {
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
	const i = partial(idx, q, species); // 6. порода по части слов
	return i ? out(i, "partial") : null;
}
