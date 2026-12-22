import { test } from "node:test";
import assert from "node:assert/strict";
import { validate } from "../scripts/validate.mjs";

const meta = { name: "pet-breed-crosswalk", version: "1.0.0", license: "CC-BY-4.0", generated: "2026-12-11", sources: [] };
const breed = (over = {}) => ({
	id: "dog-german-spitz", kind: "breed", species: "dog", name_ru: "Немецкий шпиц", name_en: "German Spitz",
	parent: null, members: [], parents: [],
	fci: { number: 97, group: 5, section: 4, status: "definitive" }, rkf: { listed: true, national: false },
	cat_registries: null, country: "DE", wikidata: "Q38559", health_ref: null,
	aliases_ru: [], aliases_en: [],
	sources: { fci: "https://www.fci.be/en/nomenclature/GERMAN-SPITZ-97.html", name_ru: "https://rkf.org.ru/", name_en: "https://www.fci.be/", country: "https://www.fci.be/", wikidata: "https://www.wikidata.org/wiki/Q38559", rkf: "https://rkf.org.ru/" },
	deprecated: false, replaced_by: null, ...over,
});
const doc = (...breeds) => ({ meta, breeds });
const has = (errs, part) => assert.ok(errs.some((e) => e.includes(part)), `нет ошибки «${part}» в ${JSON.stringify(errs)}`);

test("годная запись проходит", () => assert.deepEqual(validate(doc(breed())), []));
test("плохой id", () => has(validate(doc(breed({ id: "Dog_Spitz" }))), "bad id"));
test("дубль id", () => has(validate(doc(breed(), breed({ name_ru: "Другой", name_en: "Other", fci: null }))), "duplicate id"));
test("kind вне списка", () => has(validate(doc(breed({ kind: "race" }))), "bad kind"));
test("species вне списка", () => has(validate(doc(breed({ species: "unicorn" }))), "bad species"));
test("с 2.0: лошадь, корова, овца, коза, свинья, рыба — свои виды", () => {
	for (const sp of ["horse", "cattle", "sheep", "goat", "pig", "fish"])
		assert.deepEqual(validate(doc(breed({ id: `${sp}-a`, species: sp, kind: "species", fci: null, rkf: null, name_ru: "А", name_en: "A" }))), [], sp);
});
test("вид в id не совпадает со species", () => has(validate(doc(breed({ id: "cat-german-spitz" }))), "id prefix"));
test("variety без parent", () =>
	has(validate(doc(breed({ id: "dog-german-spitz-pomeranian", kind: "variety", fci: null, name_ru: "Померанский шпиц", name_en: "Pomeranian" }))), "variety needs parent"));
test("group без members", () =>
	has(validate(doc(breed({ id: "dog-group-spitz", kind: "group", fci: null, rkf: null, wikidata: null, country: null, name_ru: "Шпиц (не уточнён)", name_en: "Spitz (unspecified)", sources: { name_ru: "curated", name_en: "curated" } }))), "group needs members"));
test("ссылка на несуществующий id", () => {
	has(validate(doc(breed({ parent: "dog-nope" }))), "unknown id");
	has(validate(doc(breed({ replaced_by: "dog-nope", deprecated: true }))), "unknown id");
});
test("fci без источника", () => {
	const b = breed(); delete b.sources.fci;
	has(validate(doc(b)), "no source for fci");
});
test("name_ru без источника", () => {
	const b = breed(); delete b.sources.name_ru;
	has(validate(doc(b)), "no source for name_ru");
});
test("fci: плохие поля и дубль номера", () => {
	has(validate(doc(breed({ fci: { number: 0, group: 5, section: 4, status: "definitive" } }))), "bad fci");
	has(validate(doc(breed(), breed({ id: "dog-other", name_ru: "Другая", name_en: "Other" }))), "duplicate fci number");
});
test("rkf.national — только у породы без номера FCI, и у такой — обязательно", () => {
	has(validate(doc(breed({ rkf: { listed: true, national: true } }))), "rkf.national");
	has(validate(doc(breed({ fci: null }))), "rkf.national");
});
test("одно написание у двух записей одного вида", () => {
	const a = breed({ aliases_ru: ["шпиц"] });
	const b = breed({ id: "dog-japanese-spitz", name_ru: "Японский шпиц", name_en: "Japanese Spitz", fci: { number: 262, group: 5, section: 5, status: "definitive" }, aliases_ru: ["Шпиц"] });
	has(validate(doc(a, b)), "ambiguous spelling");
});
test("то же написание у разных видов — можно", () => {
	const a = breed({ id: "cat-abyssinian", species: "cat", name_ru: "Абиссинская", name_en: "Abyssinian", fci: null, rkf: null, cat_registries: { wcf: true, fife: true, tica: true, cfa: true }, sources: { name_ru: "x", name_en: "x", country: "x", wikidata: "x", cat_registries: "x" } });
	const b = breed({ id: "small_pet-guinea-pig-abyssinian", species: "small_pet", name_ru: "Абиссинская", name_en: "Abyssinian guinea pig", fci: null, rkf: null, sources: { name_ru: "x", name_en: "x", country: "x", wikidata: "x" } });
	assert.deepEqual(validate(doc(a, b)), []);
});
test("медицинские поля запрещены", () => {
	for (const k of ["lifespan", "weight", "predispositions", "size_tag"]) has(validate(doc(breed({ [k]: "x" }))), "forbidden field");
});
test("meta: лицензия и версия", () => {
	has(validate({ meta: { ...meta, license: "MIT" }, breeds: [breed()] }), "meta.license");
	has(validate({ meta: { ...meta, version: "1.0" }, breeds: [breed()] }), "meta.version");
});
test("deprecated требует replaced_by или объяснимой пустоты; replaced_by без deprecated — ошибка", () =>
	has(validate(doc(breed({ replaced_by: "dog-german-spitz" }))), "replaced_by without deprecated"));
test("поля 1.1: status, clubs, vbo, latin", () => {
	{ const b = breed({ status: "recognized", clubs: { AKC: "https://www.akc.org/dog-breeds/x/" }, vbo: "VBO:0200001", latin: null }); b.sources.vbo = "http://purl.obolibrary.org/obo/VBO_0200001"; assert.deepEqual(validate(doc(b)), []); }
	has(validate(doc(breed({ status: "famous" }))), "bad status");
	has(validate(doc(breed({ clubs: { akc: "https://www.akc.org/" } }))), "bad club");
	has(validate(doc(breed({ clubs: { AKC: "есть" } }))), "bad club");
	has(validate(doc(breed({ vbo: "0200001" }))), "bad vbo");
	has(validate(doc(breed({ status: "extinct" }))), "extinct"); // у породы из номенклатуры FCI статус «вымершая» — ошибка
});
test("1.1: латынь, VBO и статус вне FCI — только с источником", () => {
	const free = { fci: null, rkf: null, sources: { name_ru: "x", name_en: "x", country: "x", wikidata: "x" } };
	has(validate(doc(breed({ ...free, id: "dog-old", status: "extinct" }))), "no source for status");
	has(validate(doc(breed({ ...free, id: "dog-old", vbo: "VBO:0200001" }))), "no source for vbo");
	has(validate(doc(breed({ ...free, id: "dog-old", latin: "Canis familiaris" }))), "no source for latin");
	assert.deepEqual(validate(doc(breed({ ...free, id: "dog-old", status: "extinct", sources: { ...free.sources, status: "https://fi.wikipedia.org/wiki/X" } }))), []);
	// помесь без источника статуса — норма: unrecognized у designer выводится из вида записи
	assert.deepEqual(validate(doc(breed({ ...free, id: "dog-cockapoo", kind: "designer", parents: ["dog-german-spitz", "dog-german-spitz"], status: "unrecognized" }), breed())).filter((e) => !e.includes("ambiguous") && !e.includes("duplicate")), []);
});
