# ROADMAP.md — release lines

> Vydání jdou po linkách. Každé vydání má jednu tému; issue, které do témy nepatří, jde do další linky. PR cílí do release větve své linky, nikdy do `main`. Vlastní soubor product manager a každá změna jde přes PR.
>
> Linky se vedou jen tři: vydaná, aktuální, další. Zbytek backlogu linku nedostává — čeká v issues, dokud se jeho řada nedostane. Priorita jednotlivých úkolů žije dál v pinned issues a v otevřeném milestone (viz [AGENTS.md](AGENTS.md#planning-what-gets-worked-on-next)). Roadmap drží tvary vydání, ne frontu úkolů — proto tu není pořadí ani skóre.

## Vydaná linka — Čitelnost a vizuál

Téma: web se čte dobře na každém rozlišení, nic nepřetéká a slova se nelámou. Obsah je v `main`, listopad až prosinec 2026.

- PR #134: nový řádek v odstavci se zobrazí jako zlom
- PR #135: sloupce patičky dostatečně široké pro nadpisy
- PR #136: písmo na mobilech neklesne pod čitelnou velikost

Zbytek (#68, vizuální chyby patičky a homepage) zůstává v backlogu. Otevře se nová vizuální linka, až se nasbírá další vizuální práce.

## Aktuální linka — Editor bez zrád

Téma: editor v `/admin/` zvládne běžnou editaci bez znalosti repozitáře. Větev: `release/0.1`, vystřižená z `main`.

- Issue #74: Sveltia neumí editovat pages, jen čtyři kolekce
- Issue #64: hlavička se dá tiše rozbít a projeví se to až v CMS
- Issue #80: tělo článku je jen raw text, obrázky a styl se nevkládají (blocked, čeká na pojmenovanou skutečnost)

## Další linka — Viditelnost ve vyhledávačích a pro AI

Téma: Google a LLM vidí web tak, jak ho píšeme. Větev `release/0.2` se vystřihne z `main`, až na ni přijde řada.

- Issue #83: zdvojený titulek homepage v Googlu (blocked)
- Issue #88: LLM mirror pokrývá jen českou polovinu webu (blocked)

## Co čeká bez linky

Čeká v issues, dokud nedorazí fakt, rozhodnutí nebo triáž:

- Issue #40 + PR #82 (draft): Mastodon a ActivityPub, čeká na účet na instanci
- Issue #106: maratón, kam posílat fotky od účastníků
- Issue #32: migrace CSS na Tailwind (odložené)
- Issue #114: vzor z generátoru na pozadí stránek (bez skóre, netříděné)

## Generátor (vlastní repozitář)

Generátor grafiky vydává samostatně ve [filipaldi/brnosaires-generator](https://github.com/filipaldi/brnosaires-generator). Otevřený PR #28 (Schedule Poster místo Programme plagátu) tam čeká na slovo. Produktem webu se dotýká přes issue #114.
