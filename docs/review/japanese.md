# Review of the Japanese

Read by Claude, line by line: first without the English, then with it. No native speaker has read this, and nobody
listened to the audio. The questions left for a native speaker are in part 2.

## 1. What was changed

**Wrong**: a rule, a dictionary entry or the course itself says so. **Odd**: correct, but doubtful.
**Accept**: a normal answer that was marked wrong. Line ids are the ones `scripts/content_sheet.py` prints, counting from 0.
Rules without a link are Claude's own knowledge of standard grammar, not looked up.

| Line | Was | Now | Why | Label |
|---|---|---|---|---|
| ja-12.grammar[0].practice[2] | 「今日 来る？」「ううん、来ない。」 = "No, I'm not coming" | 「ケンは 今日 来る？」「ううん、来ない。」 | 来る is movement towards the speaker. About yourself you answer 行く / 行かない, as the unit's own dialogue does. The explanation now says so | Wrong |
| ja-05.grammar[1].practice[1] | option 十分 | option 五分 | On a tile of its own, the furigana showed 十分 as じゅうぶん ("enough"), not じゅっぷん | Wrong |
| ja-06.grammar[1].practice[2] | 本は かばんの 中___ あります | いぬは 先生の となり___ います | Before the gap, the furigana showed 中 as ちゅう, not なか | Wrong |
| ja-14.grammar[1].practice[2] | option 何 | option なに | On its own, the furigana showed なん; before が it is なに | Wrong |
| ja-05.phrases[3], ja-09.phrases[0], ja-10.phrases[4] | tiles 何 + を | one tile 何を | The tile showed なん, the sentence なに | Wrong |
| ja-01.words[8].example | すみません、なまえは？ | すみません、おなまえは？ | Asking a stranger's name takes お, as story 3 does | Wrong |
| ja-08.grammar[1].practice[1] | アナさんも 学生です | ゆみさんも 学生です | Ana works at a company (unit 11, stories 5 and 9); Yumi is the student (unit 1, story 1) | Wrong |
| ja-01.words[11].example, grammar[0].examples[1] | たなかさんは せんせいです | やまださんは せんせいです | Tanaka is Ana's contact at work (stories 5 and 9) | Wrong |
| ja-12.grammar[1] | "After a noun, add だ" | "After a noun or a な-adjective, add だ" | きれいだと 思います needs it too | Wrong |
| ja-s8.questions[2] | wrong option 本が あります | ペンが あります | Ken's mother says これは 本です, so two options could be defended | Wrong |
| ja-s5.questions[0] | けんさん | ケンさん | From unit 3 on, his name is in katakana | Wrong |
| ja-s1.questions[1] | これは あさですか、よるですか | あさですか、よるですか | The time of day needs no これは | Odd |
| ja-01 (three examples) | どうもありがとう…, わたしはがくせい…, たなかさんはせんせい… | With spaces between the phrases | The course puts them everywhere else | Wrong |
| kana シ, sets.k2.intro | "Three drops falling down to the right"; "シ's dots fall to the right" | Two short marks on the left, a long stroke sweeping **up** | The direction of the long stroke is what tells シ from ツ | Wrong |
| kana ほ | "a **house**'s frame: ho" | "a **home**'s frame: ho" | *House* starts with "hau", not ほ | Wrong |
| kana へ, ヘ | "as in a **hill**: he" | "where a **hen** sits: he" | *Hill* points to ひ | Wrong |
| kana い | "like two letters 'i'" | "Two **eels** …: i (said 'ee')" | An English speaker calls that letter "eye" | Wrong |
| 57 phrases in units 1–14 | none or few | more accepted answers | See below | Accept |
| Words in units 1–14 | none had an accepted alternative | 82 now do | See below | Accept |

**What is accepted now**

- **Phrases:** the same sentence with or without わたしは / あなたは; everyday dropping of を, は and も; another order (パンと コーヒーを);
  おねがいします next to ください; いくら / おいくら; じゃないです / では ありません; ありがとう for "Thank you."; 天気が いいですね for "Nice weather today".
- **Words:** the plain form of the verbs (食べる for "to eat"), and other right words: ばん, よこ, どなた, さよなら, どっち, しろ for "white", げつよう for "Monday".
  These lists are Claude's own knowledge, not looked up word by word.

**The same mistakes, again and again**

1. **Too few accepted answers.** By far the most common. Japanese drops what is clear, and a learner who did so was marked wrong.
   Someone who typed *taberu* for "to eat" was wrong too.
2. **Furigana on a piece of a sentence.** 何, 中 and 十分 have several readings, and the app read each tile, option and gap sentence
   without its neighbours. Both the cases in the course and the cause are fixed (part 4).
3. **Memory hooks chosen by spelling, not by sound** (*house*, *hill*, the letter *i*).

## 2. For a native speaker

Since 2 Jan 2027, numbers 3 and 23 are changed in the course, and 1 in unit 3 and the cards; 4, 5, 13, 14, 15, 19, 20, 21, 25 and 26 have new wordings (part 6).
Ask about the new ones instead. Numbers 1, 7 and 10 now carry a note.

About 20 minutes. For each line: would you say it there? If not, what would you say?

| | Line | Situation | Doubt | Suggestion |
|---|---|---|---|---|
| 1 | あれは だれですか。 | Asking about a person further away (unit 3; also a photo in story 4 and a singer in story 6) | Rude about a person who is really there? | あの 人は だれですか。 |
| 2 | おちゃです。プレゼントです。どうぞ。 | A shop assistant gives a customer a free tea | A shop would say サービス? | おちゃです。サービスです。 |
| 3 | もういちど ゆっくり 話して ください。 | You didn't catch what someone said | 話して or 言って? | もういちど ゆっくり 言って ください。 |
| 4 | じゃあ、あかい かばんを 一つ ください。 | Choosing the red bag instead of the white one | 一つ for a single bag you point at | じゃあ、あかいのを ください。 |
| 5 | はい、いいですね。飲みましょう。 | Accepting an invitation to coffee | はい and the repeated verb | いいですね。ぜひ。 |
| 6 | とても すきです！ | Ken sees sweets and loves them | Stiff for an excited person | だいすきです！ |
| 7 | せんせい、さようなら。 | Taught as *the* word for "goodbye" | Do adults say it? | しつれいします。 / じゃあ、また。 |
| 8 | たなかさんは にほんじんですか。 | Ana asks someone called Tanaka, on first meeting | Odd with that name? | another question |
| 9 | どこから きましたか。 | Small talk with someone new | Blunt? | どちらから？ / おくには どちらですか。 |
| 10 | コーヒーが きらいです。 | Saying what you dislike | Too strong for daily use? | コーヒーは ちょっと にがてです。 |
| 11 | すみません、土曜日は ちょっと。 | Turning down an invitation | Enough by itself? | すみません、土曜日は ちょっと…。 |
| 12 | アナさんですか。すみません、よやくは ありません。 | Hotel reception to a guest | Too plain: *さま*? | アナさまですね。もうしわけ ありません。 |
| 13 | いらっしゃいませ。おなまえは？ | Hotel reception | Too short? | おなまえを おねがいします。 |
| 14 | あれです。おちゃを どうぞ。 | Reception points out another hotel | あれ or あそこ? | あそこです。 |
| 15 | ケンの おかあさん「はじめまして。…よろしくおねがいします。」 | A mother to her son's friend, at home | Too formal? | いらっしゃい。 |
| 16 | はい、そうです。 | "Are you Japanese?" | Fine; or simply はい? | はい。 |
| 17 | わたしの かばんは どこに ありますか。 | Asking a friend at home | わたしの needed? | かばんは どこですか。 |
| 18 | いぬは 中に 入っては いけません。 | "Dogs must not come inside" | Who says this? | いぬは 入れません。 |
| 19 | なまえを 書いて ください。 | To another adult | Without お? | おなまえを 書いて ください。 |
| 20 | はい、ありました！ | Station staff finds the umbrella | | ありましたよ！ |
| 21 | わたしの かさが ありません。 | At lost property | Or "I lost it"? | かさを なくしました。 |
| 22 | いいえ、まだ ありません。 | "Have you climbed Mt Fuji?" | | いいえ、まだです。 / いいえ、ないです。 |
| 23 | おんせんにも 入りました。 | "I bathed in a hot spring in Tokyo too" | Clear that it was in Tokyo? | そこで おんせんにも 入りました。 |
| 24 | ほんとう？ ざんねん。 | A friend can't come | | えー、ざんねん。 |
| 25 | うん、アナは 来ると 思う。 | About a friend, among friends | と 思う stiff? | うん、たぶん 来るよ。 |
| 26 | 本の タイトルは 何ですか。 | Asking what someone is reading | | なんという 本ですか。 |
| 27 | わたしの いぬは 小さいです。 | About your pet | わたしの or うちの? | うちの いぬ |
| 28 | コーヒーと おちゃと どちらが いいですか。 | Offering a drink | | コーヒーと おちゃ、どちらが いいですか。 |
| 29 | パンを 四つ 食べます。 | Counting bread rolls | 四つ or 四こ? | 四こ |

## 3. What was read, and what wasn't

- **Read:** all 14 units, 10 stories, the kana words and the memory hooks: 1,167 Japanese lines, and the same again with the English and
  the answers (2,089). Every reading the furigana gives to a kanji, the romaji of the units and stories, and by script whether tiles, answers and gap
  sentences get the same reading as the whole sentence.
- **Changed:** the lines in the table; 139 lists of accepted answers (57 phrases, 82 words).
- **Checked later (31 Dec):** every reading of the Japanese voice, by script (section 5).
- **Not checked:** how the audio sounds to a person, and the learner's recorded speech; whether lines sound natural to a native ear (part 2);
  the app on screen, so also whether a memory hook fits the drawn shape; the Japanese outside the course (chat with Kai, the Read page).
- **Not certain:** two web searches, on あれは だれですか and on サービスです, settled nothing, so those lines went to part 2 unchanged.
- `docs/METHOD_TEST.md` and `docs/LEARNER_TEST.md` contain no Japanese.

## 4. The shared code and the other docs (fixed afterwards)

1. **Yes passed for no.** *un* for *ううん* is now wrong, and the learner reads why. The same goes for any long vowel that makes another word of the course.
2. **Another word passed as a typo.** これ / それ, は / が, 飲んで / 読んで and the like are now wrong. A slip that isn't a word (*gakuse*) is still "almost".
   A word the checker doesn't know still passes as a slip.
3. **Furigana without context.** Tiles, options and gap sentences are now read as in the full sentence, and a test compares the two.
4. **Romaji spacing.** Fixed: *doumo arigatou*, *ohayou gozaimasu*, *kasa*, *oyoida*, *dou shimashita ka*. *ni mo* was right: textbooks write it apart.
   Seen later in the running app, and fixed: the romaji left out the gap of an exercise (*nani o tabe___ ka*), and "may I take" read as *tottemo* ("very").
   In the kana lessons, also fixed: *paatii* was refused for パーティー (the app itself wrote *paateii*), and a question could offer
   two characters with the same sound (お and を, じ and ぢ, ず and づ), so that a right answer counted as wrong.
5. **British and American English.** The Japanese stories now say *movie* and *Mom*, like the units. Spanish story 11 still says *film* twice.
6. **ja-02** had a dialogue of three lines; it now has a fourth: そうですか。よろしくおねがいします。
7. **Branch names** in `HANDOFF.md` and `CONTENT_REVIEW.md` are up to date. The download link in `LEARNER_TEST.md` still points to the older branch.
8. **The missing `backports.zstd`** was no fault: the session installs its packages before the newest branch is merged in.

## 5. The real voices (31 Dec)

- **Readings:** the voice now says what the lesson shows in all course texts. Fixed: いちまん円 was read "ichiman maru", and ノ alone was silent.
- **Furigana:** planning later units showed words the app would have read wrongly (雨が 降ります, 絵を 描きます, 深い, この 間 and more). Fixed.
- **ja-11:** Ana said she lives and works in Osaka, but the later story is set in Tokyo. It is Tokyo now.
- **In the running app:** with the real voices on, sounds in four Japanese lessons and one story (and two Spanish lessons and a story) load and
  play to the end, most of them within a second.
- **Not solved:** in single words that start with a vowel, a soft consonant slips in before it. `docs/REAL_MODELS.md` has the details. Someone
  who speaks Japanese should listen to あお, いえ, うみ, えき and おちゃ and say how bad it is.

## 6. Read again for how people talk (2 Jan 2027)

By Claude, as a careful reader, not a native speaker. Read: 14 units, 10 stories, 190 phrase cards, the kana words, the grammar page, and the drafts: the phrasebook, 4 stories,
the titles, grammar and phrases of units 15 to 54. Not read: the 76 word packs and the word lists of units 15 to 54; the page where Kai writes texts.

**Changed in the course**, because the line was wrong, rude, or contradicted another:

| Line | Was | Now | Why |
|---|---|---|---|
| ja-13.dialogue[0..1] | Tanaka asks Ana whether she has been to Tokyo | … to Osaka | She told him in unit 11 that she lives and works in Tokyo |
| ja-03.words[10], phrases[4] | あれは だれですか。 | これは だれの ほん / かばんですか。 | *あれ* for a person is rude; [textbooks](https://oercollective.caul.edu.au/japanese/?p=615) keep これ, それ, あれ for things. あの ひと isn't taught yet |
| ja-f03-04, swap | あれはだれですか。 | どなたですか。 | The same. A note gives あの ひとは だれですか |
| ja-f11-04 | もう いいです。 = "That's enough, thank you" | もう じゅうぶんです。 | もう いいです can sound fed up. Our own knowledge; searches settled nothing |
| ja-f08-07, swap | もういい。 | もうじゅうぶんです。 | The same, ruder still |
| ja-f11-04, swap | けっこうです "more formal" | "formal, and quite firm" | It can [sound cold](https://president.jp/articles/-/59111) |
| ja-f09-08, swap | わたしもください。 | わたしにもください。 | "To me too" takes に |
| ja-10.dialogue[3], ja-s9 (twice) | もういちど ゆっくり 話して ください。 | もういちど ゆっくり おねがいします。 | To have a sentence repeated you ask 言って or おねがいします; 話して asks for the whole story. Our own knowledge |
| ja-01 さようなら, ja-07 きらい, ja-11 いけません | no warning | a note each | For long goodbyes; strong; for rules and signs |
| Phrasebook draft | もう 帰りますか。 / 靴を 脱ぎますか。 | もう 帰るんですか。 / 靴は 脱ぎますか。 | Surprise; は for the thing you ask about |

**Right but stiff, now as people would say it** (the owner said yes on 2 Jan 2027). The four older draft stories were loosened too.

| Where | Was | Now | Why |
|---|---|---|---|
| 08-kaimono | じゃあ、あかい かばんを 一つ ください。 | じゃあ、あかい かばんを ください。 | 一つ is for counting; for the one bag you point at, people leave it out. |
| 09-shuumatsu | はい、いいですね。飲みましょう。 | いいですね。行きましょう。 | はい and the repeated verb sound like a drill. |
| 10-te-kudasai | へえ。本の タイトルは 何ですか。 | へえ。何の 本ですか。 | What people ask when they see someone reading. |
| 10-te-kudasai | なまえを 書いて ください。 | おなまえを 書いて ください。 | Another adult's name takes お. |
| 12-tomodachi | うん、アナは 来ると 思う。 | うん、たぶん 来ると 思う。 | たぶん makes と 思う sound like a friend talking. |
| ja-s3 | いらっしゃいませ。おなまえは？ | いらっしゃいませ。おなまえを おねがいします。 | A hotel asks for a name this way, and says さま to guests. |
| ja-s3 | アナさんですか。すみません、よやくは ありません。 | アナさまですね。すみません、よやくは ありません。 | A hotel asks for a name this way, and says さま to guests. |
| ja-s3 | あれです。おちゃを どうぞ。 | あそこです。おちゃを どうぞ。 | どこ asks for a place, so the answer is a place. |
| ja-s4 | はじめまして、アナさん。ようこそ！ | アナさん、いらっしゃい！ はじめまして。 | What you say at your own front door. |
| ja-s7 | すみません、わたしの かさが ありません。 | すみません、かさを なくしました。 | How people report something lost. |
| ja-s7 | アナさん。はい、ありました！どうぞ。 | アナさん…。はい、ありましたよ！どうぞ。 | The staff bring good news: よ. And Ana notices, she doesn't ask. |
| ja-s7 | ありがとうございます！あ、わたしの かばんは どこですか。 | ありがとうございます！あ、かばんも ありません！ | The staff bring good news: よ. And Ana notices, she doesn't ask. |
| ja-s8 | ただいま！あ、おかしですか。とても すきです！ | ただいま！あ、おかし！だいすき！ | Nobody says です to their own mother. |
| ja-s8 | いいえ、おかしは ありません。 | おかし？ ないよ。 | Nobody says です to their own mother. |
| ja-s8 | おかあさんの 後ろに 何が ありますか。 | おかあさん、後ろの それ、何？ | Nobody says です to their own mother. |
| ja-s8 | これは 本です。とても おいしい 本です！ | これ？ 本。とても おいしい 本！ | Nobody says です to their own mother. |
| phrases | それだけです。 | これだけです。 | これだけ for what is in your hand. |
| phrases | これだけです。 | それだけです。 | これだけ for what is in your hand. |
| phrases | あさごはんを 食べません。 | あさごはんは 食べません。 | What you don't do takes は. |
| phrases | にくを食べません。 | にくは食べません。 | What you don't do takes は. |
| phrases | みぎに行ってください。 | みぎにまがってください。 | What you tell a taxi driver. |
| phrases | なまえをおしえてください。 | おなまえをおしえてください。 | Another adult's name takes お. |
| phrases | まってください。 | どうぞおかけください。 | What you say to a guest. |
| phrases | わたしが します。 | わたしが やります。 | やります is how people volunteer. |
| phrases | にほんごで 何ですか。 | にほんごで 何と いいますか。 | The usual way to ask for a word. |
| phrases | えいごで何ですか。 | えいごで何といいますか。 | The usual way to ask for a word. |

**What came back again and again**
1. *ね* and *よ* are missing from the units (`COURSE_PLAN_JA.md`, "Spoken Japanese").
2. Everyone speaks the same polite Japanese, also a son to his mother.
3. The phrase cards are the most natural part; the dialogues of units 1 to 10 the least.

**For a native speaker, about the new lines:** is おはしは ごりようですか what a clerk says (ja-s35)? Do people under sixty still say ちょっと そこまで (ja-s36)? Is
「ちょっと」は「すみません」ですよ how you would explain it (ja-s38)? Would Yumi say しらない？ for "have you seen it?" (ja-s40)?

**And about the drafts ja-s42 to ja-s49:** would Yumi say この でんわは？ for "what about this phone?" (ja-s44)? Is あ、いいです to a colleague's offer polite enough (ja-s46)?
Would a man near sixty say やばい, even as a joke (ja-s47)?

**Not checked:** nobody has listened. That the voice reads every line as the furigana shows was compared by script: 4,447 texts, no difference.
