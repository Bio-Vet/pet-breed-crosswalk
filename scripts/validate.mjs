/** Dependency-free validator for data/breeds.json (CI runs on every push). */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { canon } from "../normalize.mjs";

const KINDS = new Set(["breed", "variety", "group", "designer", "species", "mix", "unknown"]);
const SPECIES = new Set(["dog", "cat", "rabbit", "small_pet", "ferret", "bird", "reptile", "horse", "cattle", "sheep", "goat", "pig", "fish", "other"]);
const ID = new RegExp(`^(${[...SPECIES].join("|")})-[a-z0-9]+(-[a-z0-9]+)*$`);
const SPECIAL = new Set(["mix", "unknown"]); // ids без вида: подходят любому виду
const FORBIDDEN = ["lifespan", "weight", "predispositions", "size_tag", "size", "diseases", "health"]; // медицина живёт в breed-health-reference
const SOURCED = ["name_ru", "name_en", "name_orig", "fci", "rkf", "cat_registries", "country", "wikidata", "vbo", "latin"];
const STATUS = new Set(["recognized", "unrecognized", "experimental", "extinct"]); // null — не порода (группа, вид, метис)
const REGISTRIES = ["wcf", "fife", "tica", "cfa"];

export function validate(d) {
	const errors = [];
	const err = (m) => errors.push(m);
	if (d?.meta?.license !== "CC-BY-4.0") err("meta.license must be CC-BY-4.0");
	if (!/^\d+\.\d+\.\d+$/.test(d?.meta?.version ?? "")) err("meta.version must be semver");
	const breeds = d?.breeds ?? [];
	if (!breeds.length) err("breeds is empty");

	const ids = new Set();
	for (const b of breeds) {
		if (ids.has(b.id)) err(`"${b.id}": duplicate id`);
		ids.add(b.id);
	}
	const fciSeen = new Map();
	const spell = new Map(); // species|canon → id
	for (const b of breeds) {
		const at = `"${b.id ?? "?"}"`;
		if (!SPECIAL.has(b.id) && !ID.test(b.id ?? "")) err(`${at}: bad id`);
		if (!KINDS.has(b.kind)) err(`${at}: bad kind "${b.kind}"`);
		if (!SPECIES.has(b.species)) err(`${at}: bad species "${b.species}"`);
		else if (!SPECIAL.has(b.id) && !String(b.id).startsWith(b.species + "-")) err(`${at}: id prefix must match species "${b.species}"`);
		for (const k of FORBIDDEN) if (k in b) err(`${at}: forbidden field "${k}" (health data lives in breed-health-reference)`);

		if (b.kind === "variety" && !b.parent) err(`${at}: variety needs parent`);
		if (b.kind === "group" && !(b.members ?? []).length) err(`${at}: group needs members`);
		if (b.kind === "designer" && (b.parents ?? []).length < 2) err(`${at}: designer needs two parents`);
		for (const ref of [b.parent, b.replaced_by, ...(b.members ?? []), ...(b.parents ?? [])])
			if (ref != null && !ids.has(ref)) err(`${at}: unknown id "${ref}"`);
		if (b.replaced_by && !b.deprecated) err(`${at}: replaced_by without deprecated`);

		if (!b.name_ru && !b.name_en) err(`${at}: needs name_ru or name_en`);
		for (const k of SOURCED) {
			if (b[k] == null) continue;
			const s = b.sources?.[k];
			if (typeof s !== "string" || !s.trim()) err(`${at}: no source for ${k}`);
		}
		if (b.fci != null) {
			const f = b.fci;
			const ok = Number.isInteger(f.number) && f.number > 0 && Number.isInteger(f.group) && f.group >= 1 && f.group <= 10 &&
				(f.section == null || (Number.isInteger(f.section) && f.section > 0)) && ["definitive", "provisional"].includes(f.status);
			if (!ok) err(`${at}: bad fci ${JSON.stringify(f)}`);
			else if (b.kind !== "variety" && !b.deprecated) {
				if (fciSeen.has(f.number)) err(`${at}: duplicate fci number ${f.number} (also ${fciSeen.get(f.number)})`);
				fciSeen.set(f.number, b.id);
			}
		}
		// national — «признана РКФ, но не FCI»: с номером FCI несовместимо, без него обязательно
		if (b.rkf != null && b.rkf.national !== (b.fci == null)) err(`${at}: rkf.national must be true exactly when there is no FCI number`);
		if (b.cat_registries != null)
			for (const r of REGISTRIES) if (![true, false, null].includes(b.cat_registries[r])) err(`${at}: bad cat_registries.${r}`);
		if (b.country != null && !/^[A-Z]{2}$/.test(b.country)) err(`${at}: country must be ISO 3166-1 alpha-2`);
		if (b.wikidata != null && !/^Q\d+$/.test(b.wikidata)) err(`${at}: bad wikidata id`);

		if (b.status != null && !STATUS.has(b.status)) err(`${at}: bad status "${b.status}"`);
		if (b.status === "extinct" && (b.fci || b.rkf)) err(`${at}: extinct, but listed by FCI or RKF`);
		// «вымершая», «экспериментальная», «непризнанная» — утверждение о породе: нужен источник (у помеси unrecognized выводится из kind)
		if (["extinct", "experimental", "unrecognized"].includes(b.status) && b.kind !== "designer" && !b.sources?.status) err(`${at}: no source for status`);
		for (const [c, u] of Object.entries(b.clubs ?? {})) if (!/^[A-Z][A-Z-]{1,9}$/.test(c) || !/^https?:\/\//.test(u)) err(`${at}: bad club ${c}: ${u}`);
		if (b.vbo != null && !/^VBO:\d{7}$/.test(b.vbo)) err(`${at}: bad vbo id`);

		if (b.deprecated) continue;
		for (const s of new Set([b.name_ru, b.name_en, b.name_orig, ...(b.aliases_ru ?? []), ...(b.aliases_en ?? [])].filter(Boolean).map(canon))) {
			if (!s) continue;
			const key = `${b.species}|${s}`;
			if (spell.has(key) && spell.get(key) !== b.id) err(`${at}: ambiguous spelling "${s}" (also ${spell.get(key)})`);
			spell.set(key, b.id);
		}
	}
	return errors;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
	const path = process.argv[2] ?? new URL("../data/breeds.json", import.meta.url);
	const d = JSON.parse(readFileSync(path, "utf8"));
	const errors = validate(d);
	if (errors.length) {
		console.error(errors.join("\n"));
		console.error(`\n${errors.length} error(s)`);
		process.exit(1);
	}
	const by = {};
	for (const b of d.breeds) by[b.kind] = (by[b.kind] ?? 0) + 1;
	console.log(`OK: ${d.breeds.length} records ${JSON.stringify(by)}, v${d.meta.version}`);
}
