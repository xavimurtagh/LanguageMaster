# Review of the Spanish

Read by Claude, line by line: first without the English, then with it. No native speaker has read this, and nobody
listened to the audio. The questions left for a native speaker are in part 2.

## 1. What was changed

**Wrong**: a rule, a dictionary entry or the course itself says so. **Odd**: correct, but doubtful; changed after looking it up.
**Accept**: a normal answer that was marked wrong. **Spain**: Spain says it differently; only Spain's version changed.
Line ids are the ones `scripts/content_sheet.py` prints, counting from 0.

| Line | Was | Now | Why | Label |
|---|---|---|---|---|
| es-05.mission.turns[5] | ¡Es de Carlos! = "It's from Carlos!" | ¡Invita Carlos! = "It's on Carlos!" | *Ser de* says whose something is, so the line made it Carlos's own bill. *Invitar* is "to pay for someone" (dictionary of the RAE); "invita la casa" is built the same way | Wrong |
| es-05.grammar[0] | "Use **un** with masculine nouns and **una** with feminine ones" | Adds: *agua* is feminine, but you say *el agua*, *un agua* | The unit teaches *un agua*, so a learner would conclude that it is masculine | Wrong |
| es-05.mission.turns[3] | "Eso es todo, gracias" wasn't understood | It ends the order, like *nada más* | A normal way to finish an order | Accept |
| es-01.grammar[0].practice[1] | options llamas / llamo / **llaman** | llamas / llamo / **llama** | *¿Cómo te llaman?* is a correct question ("What do people call you?"), so two options were right | Wrong |
| es-06.words[1, 3, 4, 5], grammar[0] | pesos | euros, only in Spain's version | Spain's money. "El té cuesta cincuenta euros" would be absurd, so that one is "Tengo cincuenta euros" | Spain |
| es-02.grammar[0].examples[2] | Carlos es de Cuba | Carlos es de México | Carlos says "Soy de México" in stories 2 and 4 | Wrong |
| es-10.grammar[0] | "Words ending in -e or a consonant … are the same for masculine and feminine" | "Most words ending in …" | *español / española*, *trabajador / trabajadora* do change | Wrong |
| es-08.words[11], grammar[1], dialogue[3] | todo derecho | todo recto, only in Spain's version | Spain says *todo recto* ([Sublearn](https://sublearn.com/learn/es/phrases/es-todo-recto), a teaching site; no better source found) | Spain |
| es-10.dialogue[2] | veinte dólares | veinte euros, only in Spain's version | Spain's money | Spain |
| es-02.phrases[0–4] | only without *yo / tú / ella* (or only with it) | Both ways; "Soy de Lima también" | The pronoun is optional, and beginners often use it | Accept |
| es-03.phrases[0–3] | one form | + ¿Qué tal?, ¿Cómo está usted?, "Muy bien, gracias", "Hoy estoy feliz", with *yo* | Normal answers to "How are you?", "I'm very well, thank you", "Today I'm happy" | Accept |
| es-04.phrases[0, 1, 2, 4] | one form | + mi mamá, mi papá, "¿Tienes hermanos o hermanas?", with *yo / tú* | *Mamá / papá* are the everyday words in much of Latin America | Accept |
| es-07.phrases[2], es-08.phrases[1], es-10.phrases[2, 3] | | + "Vivo con mi familia en Bogotá", "¿Hay alguna farmacia…?", "Este vestido rojo me gusta", "El pantalón me queda bien" | Same meaning, equally normal | Accept |
| es-15.grammar[0].practice[1] | De niño, mi casa ___ muy grande | Cuando era niño, mi casa ___ muy grande | *De niño* describes the subject of its sentence, and here that is the house | Wrong |
| es-16.grammar[1] | "**Deber** + verb means 'should' and sounds like advice" | "means 'must' or 'should'; from a doctor it is firm advice" | *Deber* is "to be obliged to" (dictionary of the RAE); plain "should" is closer to *debería* | Wrong |
| es-s1.questions[0] | ¿Quién dice «buenas noches»? Pedro / Ana / Eva | Pedro / Carlos / Eva | Ana says it too, in panel 3, so two options were right | Wrong |
| es-s5.panels[0] | Papá, es Carlos. | Papá, este es Carlos. | Without *este* it answers "who is it?" (at the door, on the phone). [Introductions use *este es*](https://www.tellmeinspanish.com/vocab/introduce-in-spanish) | Odd |
| es-13 (words 1, 7, 10, 11, both grammar notes, phrase 1, dialogue 3), es-18.dialogue[2] | ¿Recibiste mi correo?, ¿Leíste mi mensaje?, "Anoche comí…" | ¿Recibiste mi correo **ayer**? and so on; a sentence about *he comprado* in the note. Only in Spain's version | Without a time, Spain says *¿Has recibido…?*, which the course doesn't teach. With *ayer*, the taught form is right. *Comer* at night is *cenar* in Spain, so those examples moved to the day or lost *anoche* | Spain |
| es-16.title | En el consultorio | En el médico, only in Spain's version | Spain calls it *la consulta*, or simply *el médico* | Spain |
| es-11.phrases[3, 4], es-13.phrases[1, 2], es-14.phrases[0], es-15.phrases[0, 3, 4], es-16.phrases[4], es-18.phrases[1, 2, 4] | | + other word order, *este domingo*, *trabajo desde casa*, *correo electrónico*, *hace una hora que llegué*, *en bici*, *¿Tiene dolor de garganta?*, *te voy a llamar*, *al celular*; for Spain *no coge el móvil* | Same meaning, equally normal | Accept |

**Second pass: Spain and Latin America** (units 5 and 6 left alone, because people are about to test them)

Every line was sorted: the same in both (nearly all), different in Spain, or different between Latin American countries.

| Line | Latin America | Spain | Why |
|---|---|---|---|
| es-01.scenes[1].lines[3], es-s6.panels[7], es-s7.panels[7] | Mucho gusto | Encantada / Encantado | [Heard more in Spain](https://migaku.com/blog/spanish/nice-to-meet-you-in-spanish). The word taught stays *mucho gusto*: it is right in both and the same for men and women |
| es-11.dialogue[3] | Sí, perfecto | Vale, perfecto | *Vale* is Spain's everyday "OK" |
| es-s11.panels[0] | Hoy hay una de amor | Hoy ponen una de amor | What Spain says of a film that is on |

A word's card can now say how other regions say it (`note`). 19 words have one: *mucho gusto, adiós, hasta luego, eres, la madre, comer,
la escuela, el español, claro, ducharse, temprano, jugar, enfermo, el autobús, el boleto, la maleta, ahora mismo, contestar, lavar*.
Looked up: *encantado*, [*jugar (al) fútbol*](https://www.rae.es/dpd/jugar), [*vos*](https://www.rae.es/dpd/voseo) and Spain's *comer*. The rest is
Claude's own knowledge: a native speaker from each side should read all the notes.

**The same mistakes, again and again**

1. **Too few accepted answers.** By far the most common: units 2–4 had almost none.
2. **Single words had no accepted alternatives at all.** A learner who typed *¿cuál es tu nombre?* for "what's your name?" was
   marked wrong. Fixed: 92 of the 216 words now have an `accept` list, such as *regresar* for "to come back", *el doctor* for
   "the doctor" and *roja* for "red". These words are also no longer offered as a wrong choice for that meaning.
   The lists are Claude's own knowledge, not looked up word by word.
3. **Spain's version was hardly adapted** beyond single words: money, *todo recto*, and the past without a time. Fixed; *vosotros*
   and *he comido* came with unit 19.

## 2. For a native speaker

**Decided by the owner on 31 Dec 2026.** They read this table and changed four lines (4, 6, 13 and 17); the rest stays as it is.
The course teaches Spanish that is understood everywhere, in two versions, Latin America and Spain. It won't wait for a reader from every country:
learners pick up what is special to a place when they are there. A native speaker is still welcome to read the table, and one is enough.

About 20 minutes. For each line: would you say it there? If not, what would you say? Please note your country.
Lines 1–12 matter most: people are about to test that unit. The *Line* column shows what stood there before.

| | Line | Situation | Doubt | Suggestion |
|---|---|---|---|---|
| 1 | ¡Hola! ¿Qué quieres? | A waitress to a customer she doesn't know | Blunt? (*Tú* is meant: it is a relaxed café) | ¿Qué te traigo? / ¿Qué va a tomar? / Spain: ¿Qué te pongo? |
| 2 | ¿Pagada? ¿Por quién? | A friend, surprised that the bill is paid | Textbook | ¿Quién pagó? / Spain: ¿Quién la ha pagado? |
| 3 | Por un hombre. Se llama Mateo. | The waitress answers | Stiff; *un hombre* about a customer | Un chico. / Un señor. Se llama Mateo. |
| 4 | La cuenta está pagada. ¡Invita Carlos! | The waitress: Carlos has paid for you (new line) | Clear and natural in your country? | **Changed:** Ya está pagada. Te invita Carlos. |
| 5 | ¡Hola, hermana! ¿Qué tal? | A brother surprises his sister at the café | Do brothers say *hermana*? | **Changed (2 Jan 2027):** Eva says "¿Tu hermano? ¡Está aquí!", and Mateo "¡Sorpresa, hermanita!" |
| 6 | Hoy el pan no cuesta nada. | The waitress; the bread is already paid for | Long-winded | **Changed:** Hoy el pan es gratis. (And in the lines around it: "¿Gratis?", "Hoy es gratis.") |
| 7 | El pan está muy bueno. ¿Cuánto cuesta? | A customer who has just eaten it | After eating, rather *¿Cuánto es?* | ¿Cuánto es? |
| 8 | Quiero un café, por favor. | A customer orders | Polite enough? | Un café, por favor. / Me da un café… |
| 9 | ¿Qué tal? ¿Todo bien? | The waitress checks on the table | Both together? | ¿Todo bien? |
| 10 | Quiero pan con queso, por favor. | Ordering a snack at a café | Does anyone order this? | un sándwich / una tostada / un bocadillo |
| 11 | Muy bien. ¿Y tú? | The waitress, after an order, turns to the next person | *Muy bien* after every order | Perfecto. / Claro. |
| 12 | ¿Perdón? | The waitress didn't understand | Natural everywhere? | ¿Cómo? / Mexico: ¿Mande? |
| 13 | ¿Cómo te llamas? | A waitress wants the name for the cup | Sounds like getting to know someone | **Changed:** ¿A nombre de quién? —A nombre de Ana. |
| 14 | —¿Un café? —¡Un café, por favor! | Accepting an offer | Repeats the offer | Sí, gracias. |
| 15 | ¡Buenas noches! ¡Hasta luego! | To a neighbour, at night | Rather until tomorrow | ¡Hasta mañana! |
| 16 | Encantado. / Encantada. | Two young people meet, **in Spain** (changed there) | Or something more casual? | ¡Hola! ¿Qué tal? |
| 17 | El parque está todo derecho. | Giving directions | With *está*? | **Changed:** Sigue todo derecho. / Spain: Sigue todo recto. (In the conversation and the note too) |
| 18 | ¡No hay sonido! | A colleague in a video call | They'd mention the person | ¡No te oímos! / No se te oye. |
| 19 | Ana no contesta el móvil. | **In Spain** | *Contestar **al*** or *coger*? | Ana no coge el móvil. |
| 20 | Estoy un poco mal. | Asked how you are | Said like this? | No estoy muy bien. |
| 21 | Mi madre / mi padre | Talking about your parents, **in Latin America** | Cold? Should we teach *mamá / papá*? | Mi mamá / mi papá |
| 22 | ¿Cómo se llama tu madre? | Asking a friend, **in Mexico** | Does *tu madre* sound rude? | ¿Cómo se llama tu mamá? |
| 23 | ¿Y comiste algo? —Sí, anoche comí pan con queso. | After working until nine | Rather *cenar*? | ¿Y cenaste? |
| 24 | No, no lo leí. Lo leo ahora mismo. | A friend asks about a message | *Todavía no* missing | No, todavía no. Ahora lo leo. |
| 25 | Te llamo ahora mismo. | On the phone, **in Mexico** | *Ahorita*? | Te llamo ahorita. |
| 26 | Jugaba al fútbol con mis amigos. | Someone from Peru | With *al*? | Jugaba fútbol… |
| 27 | Me ducho por la mañana. | Daily routine, **in Latin America** | *En la mañana*? *Me baño*? | Me baño en la mañana. |
| 28 | ¿Tiene una en negro? | In a shop, about this shirt | | ¿La tiene en negro? |
| 29 | ¡Qué barata! | To the shop assistant, about the price | Would you say it to them? | ¡Qué bien de precio! |
| 30 | Tengo una reserva. | At a hotel, **in Mexico** | *Reservación*? | Tengo una reservación. |
| 31 | Un boleto para Lima, por favor. | Buying a bus or train ticket | *Boleto, pasaje, tiquete*? | Un pasaje a Lima… |
| 32 | Hoy hay una de amor. | Inviting a friend to a film | | Hoy dan una romántica. |
| 33 | ¿Qué le pasa? | A doctor to a patient | Could sound annoyed | ¿Qué tiene? / Cuénteme. |
| 34 | Nadé mucho en la playa. | Telling about a weekend | You swim in the sea | Nadé mucho en el mar. |
| 35 | ¿Han estado en el restaurante mexicano? | To two friends, **in Latin America** | Or the simple past? | ¿Ya fueron al restaurante mexicano? |
| 36 | Yo ya he comido allí y es genial. | About a restaurant, **in Latin America** | *Ya comí ahí*? | Ya comí ahí y es buenísimo. |
| 37 | Todavía no hemos comido. | Asked to eat together, **in Argentina** | *Todavía no comimos*? | |
| 38 | Hoy he comido en casa. | **In the Canaries, Galicia or Asturias** | *Hoy comí*? | |
| 39 | Ana y Carlos, ¿dónde están sus fotos? | To two friends, **in Latin America** | Clear, or rather *las fotos de ustedes*? | ¿Dónde están las fotos de ustedes? |
| 40 | ¿Qué tal sus vacaciones? —¡Geniales! | Two friends are back from a trip, **in Latin America** | *¿Cómo les fue?* | ¿Qué tal las vacaciones? |
| 41 | Ana y Carlos, los llamo mañana. | To two friends, **in Latin America** | *Los* or *les*? | Les llamo mañana. |
| 42 | ¿Nos vemos el sábado? | Arranging to meet, **in Spain** | Is *quedamos* the normal way? | ¿Quedamos el sábado? |
| 43 | Sigue todo derecho y gira a la izquierda. | On the phone, **in Mexico, Colombia, Argentina** | *Gira*, or *dobla, voltea, da vuelta*? | |
| 44 | ¡Venid a la fiesta! | To several friends, **in Spain** | Do you say *venid* or *venir*? | |

**Units 19 to 22 are new** (written after this review): please read all of them. Print them with `scripts/content_sheet.py es-19 --meaning`,
`es-20`, `es-21` and `es-22`, and again with `--variant es-ES`.

**Drafts, not in the app yet:** what to read, and in which order, is in [COURSE_PLAN.md](../COURSE_PLAN.md) ("For a native reader").

## 3. What was read, and what wasn't

- **Read:** all 18 units and 11 stories: 1,243 Spanish lines, and the same again with the English and the answers (2,349).
- **Changed for everyone:** 41 lines, not counting the `accept` lists of single words. 29 of them only accept more answers; 12 changed the Spanish, the English or a note.
- **Changed only for Spain:** 36 more lines in the first pass, English included; the second pass is listed above.
- **Not checked:** the audio, and the learner's recorded speech; whether lines sound natural to a native ear (part 2);
  the app on screen; the words of the Spanish outside the course (chat with Kai, the Read page); country differences
  other than Spain against Latin America as a whole.
- **Not certain:** the web gave little on how waiters or friends really talk, so those lines went to part 2 unchanged.
