// araclar/veri_uret.py üretir, elle değiştirme.
const VERI = {
"varsayilan": {
"perde": 0.0,
"tini": 0.0,
"nefes": 0.0,
"parlak": 0.0,
"metal": 0.0,
"bozulma": 0.0,
"yanki": 0.0,
"mekan": 0.0,
"kazanc": 0.0,
"kapi": 0.15,
"taban": 120.0,
"kip": "normal",
"telsiz": false
},
"kalici": [
"kazanc",
"kapi",
"taban"
],
"efektler": [
[
"normal",
"Normal",
{}
],
[
"kalin",
"Kalın ses",
{
"perde": -4,
"tini": -2
}
],
[
"ince",
"İnce ses",
{
"perde": 5,
"tini": 2.5
}
],
[
"sincap",
"Sincap",
{
"perde": 11,
"tini": 6
}
],
[
"canavar",
"Canavar",
{
"perde": -9,
"tini": -5,
"bozulma": 0.25,
"mekan": 0.2
}
],
[
"robot",
"Robot",
{
"kip": "robot",
"metal": 0.15
}
],
[
"uzayli",
"Uzaylı",
{
"perde": 4,
"tini": -4,
"metal": 0.6
}
],
[
"telsiz",
"Telsiz",
{
"telsiz": true,
"bozulma": 0.45
}
],
[
"magara",
"Mağara",
{
"perde": -1,
"yanki": 0.45,
"mekan": 0.7
}
],
[
"fisilti",
"Fısıltı",
{
"kip": "fisilti"
}
],
[
"hayalet",
"Hayalet",
{
"kip": "fisilti",
"tini": -3,
"yanki": 0.5,
"mekan": 0.8
}
]
],
"anime": [
[
"nazuna-nanakusa",
"Nazuna Nanakusa",
"Call of the Night",
215.0,
{
"tini": 3.0,
"nefes": 0.28,
"parlak": -0.1
}
],
[
"kou-yamori",
"Kou Yamori",
"Call of the Night",
190.0,
{
"tini": 2.0,
"nefes": 0.12,
"parlak": 0.0
}
],
[
"akira-asai",
"Akira Asai",
"Call of the Night",
235.0,
{
"tini": 3.5,
"nefes": 0.1,
"parlak": 0.0
}
],
[
"naruto-uzumaki",
"Naruto Uzumaki",
"Naruto",
245.0,
{
"tini": 3.0,
"nefes": 0.15,
"parlak": 0.25
}
],
[
"sasuke-uchiha",
"Sasuke Uchiha",
"Naruto",
135.0,
{
"tini": 0.5,
"nefes": 0.1,
"parlak": -0.1
}
],
[
"sakura-haruno",
"Sakura Haruno",
"Naruto",
275.0,
{
"tini": 4.0,
"nefes": 0.05,
"parlak": 0.25
}
],
[
"kakashi-hatake",
"Kakashi Hatake",
"Naruto",
115.0,
{
"tini": 0.0,
"nefes": 0.2,
"parlak": -0.2
}
],
[
"hinata-hyuga",
"Hinata Hyuga",
"Naruto",
270.0,
{
"tini": 4.0,
"nefes": 0.35,
"parlak": -0.1
}
],
[
"itachi-uchiha",
"Itachi Uchiha",
"Naruto",
105.0,
{
"tini": -0.5,
"nefes": 0.2,
"parlak": -0.25
}
],
[
"gaara",
"Gaara",
"Naruto",
125.0,
{
"tini": 0.5,
"nefes": 0.25,
"parlak": -0.2
}
],
[
"jiraiya",
"Jiraiya",
"Naruto",
120.0,
{
"tini": -1.5,
"nefes": 0.05,
"parlak": 0.15
}
],
[
"monkey-d-luffy",
"Monkey D. Luffy",
"One Piece",
255.0,
{
"tini": 3.0,
"nefes": 0.1,
"parlak": 0.35
}
],
[
"roronoa-zoro",
"Roronoa Zoro",
"One Piece",
105.0,
{
"tini": -1.5,
"nefes": 0.05,
"parlak": -0.1
}
],
[
"nami",
"Nami",
"One Piece",
255.0,
{
"tini": 3.5,
"nefes": 0.05,
"parlak": 0.2
}
],
[
"sanji",
"Sanji",
"One Piece",
125.0,
{
"tini": -0.5,
"nefes": 0.15,
"parlak": 0.0
}
],
[
"tony-tony-chopper",
"Tony Tony Chopper",
"One Piece",
330.0,
{
"tini": 6.5,
"nefes": 0.05,
"parlak": 0.2
}
],
[
"nico-robin",
"Nico Robin",
"One Piece",
195.0,
{
"tini": 2.0,
"nefes": 0.2,
"parlak": -0.15
}
],
[
"brook",
"Brook",
"One Piece",
135.0,
{
"tini": -1.0,
"nefes": 0.1,
"parlak": 0.2,
"mekan": 0.15
}
],
[
"son-goku",
"Son Goku",
"Dragon Ball",
250.0,
{
"tini": 2.5,
"nefes": 0.1,
"parlak": 0.3
}
],
[
"vegeta",
"Vegeta",
"Dragon Ball",
130.0,
{
"tini": -1.0,
"nefes": 0.1,
"parlak": 0.15,
"bozulma": 0.06
}
],
[
"piccolo",
"Piccolo",
"Dragon Ball",
95.0,
{
"tini": -2.5,
"nefes": 0.05,
"parlak": -0.15
}
],
[
"frieza",
"Frieza",
"Dragon Ball",
200.0,
{
"tini": 1.0,
"nefes": 0.15,
"parlak": 0.3
}
],
[
"bulma",
"Bulma",
"Dragon Ball",
265.0,
{
"tini": 3.5,
"nefes": 0.05,
"parlak": 0.3
}
],
[
"ichigo-kurosaki",
"Ichigo Kurosaki",
"Bleach",
140.0,
{
"tini": 0.0,
"nefes": 0.08,
"parlak": 0.1
}
],
[
"rukia-kuchiki",
"Rukia Kuchiki",
"Bleach",
205.0,
{
"tini": 2.5,
"nefes": 0.08,
"parlak": 0.0
}
],
[
"sosuke-aizen",
"Sosuke Aizen",
"Bleach",
100.0,
{
"tini": -1.0,
"nefes": 0.15,
"parlak": -0.2
}
],
[
"orihime-inoue",
"Orihime Inoue",
"Bleach",
290.0,
{
"tini": 4.5,
"nefes": 0.15,
"parlak": 0.15
}
],
[
"eren-yeager",
"Eren Yeager",
"Attack on Titan",
155.0,
{
"tini": 0.5,
"nefes": 0.1,
"parlak": 0.2
}
],
[
"mikasa-ackerman",
"Mikasa Ackerman",
"Attack on Titan",
205.0,
{
"tini": 2.5,
"nefes": 0.15,
"parlak": -0.15
}
],
[
"armin-arlert",
"Armin Arlert",
"Attack on Titan",
225.0,
{
"tini": 3.0,
"nefes": 0.15,
"parlak": 0.05
}
],
[
"levi-ackerman",
"Levi Ackerman",
"Attack on Titan",
125.0,
{
"tini": 0.0,
"nefes": 0.15,
"parlak": -0.1
}
],
[
"hange-zoe",
"Hange Zoe",
"Attack on Titan",
235.0,
{
"tini": 2.5,
"nefes": 0.08,
"parlak": 0.25
}
],
[
"erwin-smith",
"Erwin Smith",
"Attack on Titan",
110.0,
{
"tini": -2.0,
"nefes": 0.05,
"parlak": 0.1
}
],
[
"tanjiro-kamado",
"Tanjiro Kamado",
"Demon Slayer",
165.0,
{
"tini": 1.0,
"nefes": 0.12,
"parlak": 0.1
}
],
[
"nezuko-kamado",
"Nezuko Kamado",
"Demon Slayer",
300.0,
{
"tini": 4.5,
"nefes": 0.2,
"parlak": 0.0
}
],
[
"zenitsu-agatsuma",
"Zenitsu Agatsuma",
"Demon Slayer",
195.0,
{
"tini": 1.5,
"nefes": 0.1,
"parlak": 0.4
}
],
[
"inosuke-hashibira",
"Inosuke Hashibira",
"Demon Slayer",
125.0,
{
"tini": -1.5,
"nefes": 0.05,
"parlak": 0.2,
"bozulma": 0.1
}
],
[
"giyu-tomioka",
"Giyu Tomioka",
"Demon Slayer",
115.0,
{
"tini": -0.5,
"nefes": 0.15,
"parlak": -0.25
}
],
[
"shinobu-kocho",
"Shinobu Kocho",
"Demon Slayer",
255.0,
{
"tini": 3.5,
"nefes": 0.35,
"parlak": 0.0
}
],
[
"kyojuro-rengoku",
"Kyojuro Rengoku",
"Demon Slayer",
140.0,
{
"tini": -1.0,
"nefes": 0.03,
"parlak": 0.3
}
],
[
"muzan-kibutsuji",
"Muzan Kibutsuji",
"Demon Slayer",
110.0,
{
"tini": -1.0,
"nefes": 0.2,
"parlak": -0.15
}
],
[
"yuji-itadori",
"Yuji Itadori",
"Jujutsu Kaisen",
150.0,
{
"tini": 0.5,
"nefes": 0.08,
"parlak": 0.15
}
],
[
"megumi-fushiguro",
"Megumi Fushiguro",
"Jujutsu Kaisen",
120.0,
{
"tini": 0.0,
"nefes": 0.15,
"parlak": -0.2
}
],
[
"nobara-kugisaki",
"Nobara Kugisaki",
"Jujutsu Kaisen",
235.0,
{
"tini": 3.0,
"nefes": 0.06,
"parlak": 0.2
}
],
[
"satoru-gojo",
"Satoru Gojo",
"Jujutsu Kaisen",
135.0,
{
"tini": 0.0,
"nefes": 0.15,
"parlak": 0.1
}
],
[
"ryomen-sukuna",
"Ryomen Sukuna",
"Jujutsu Kaisen",
90.0,
{
"tini": -3.0,
"nefes": 0.1,
"parlak": -0.05,
"bozulma": 0.08,
"mekan": 0.12
}
],
[
"izuku-midoriya",
"Izuku Midoriya",
"My Hero Academia",
225.0,
{
"tini": 2.5,
"nefes": 0.15,
"parlak": 0.15
}
],
[
"katsuki-bakugo",
"Katsuki Bakugo",
"My Hero Academia",
145.0,
{
"tini": -0.5,
"nefes": 0.12,
"parlak": 0.3,
"bozulma": 0.12
}
],
[
"ochaco-uraraka",
"Ochaco Uraraka",
"My Hero Academia",
280.0,
{
"tini": 4.5,
"nefes": 0.12,
"parlak": 0.1
}
],
[
"shoto-todoroki",
"Shoto Todoroki",
"My Hero Academia",
120.0,
{
"tini": 0.5,
"nefes": 0.15,
"parlak": -0.2
}
],
[
"all-might",
"All Might",
"My Hero Academia",
125.0,
{
"tini": -3.0,
"nefes": 0.03,
"parlak": 0.25
}
],
[
"himiko-toga",
"Himiko Toga",
"My Hero Academia",
295.0,
{
"tini": 4.5,
"nefes": 0.25,
"parlak": 0.2
}
],
[
"light-yagami",
"Light Yagami",
"Death Note",
125.0,
{
"tini": 0.0,
"nefes": 0.12,
"parlak": 0.0
}
],
[
"l-lawliet",
"L Lawliet",
"Death Note",
120.0,
{
"tini": 0.5,
"nefes": 0.25,
"parlak": -0.25
}
],
[
"misa-amane",
"Misa Amane",
"Death Note",
300.0,
{
"tini": 4.5,
"nefes": 0.08,
"parlak": 0.35
}
],
[
"ryuk",
"Ryuk",
"Death Note",
85.0,
{
"tini": -4.0,
"nefes": 0.2,
"parlak": 0.0,
"bozulma": 0.12
}
],
[
"edward-elric",
"Edward Elric",
"Fullmetal Alchemist",
230.0,
{
"tini": 2.5,
"nefes": 0.1,
"parlak": 0.25
}
],
[
"alphonse-elric",
"Alphonse Elric",
"Fullmetal Alchemist",
290.0,
{
"tini": 4.0,
"nefes": 0.08,
"parlak": 0.0,
"metal": 0.12,
"mekan": 0.15
}
],
[
"roy-mustang",
"Roy Mustang",
"Fullmetal Alchemist",
110.0,
{
"tini": -1.0,
"nefes": 0.12,
"parlak": -0.1
}
],
[
"winry-rockbell",
"Winry Rockbell",
"Fullmetal Alchemist",
255.0,
{
"tini": 3.5,
"nefes": 0.06,
"parlak": 0.15
}
],
[
"gon-freecss",
"Gon Freecss",
"Hunter x Hunter",
290.0,
{
"tini": 4.5,
"nefes": 0.06,
"parlak": 0.2
}
],
[
"killua-zoldyck",
"Killua Zoldyck",
"Hunter x Hunter",
245.0,
{
"tini": 3.5,
"nefes": 0.12,
"parlak": 0.1
}
],
[
"kurapika",
"Kurapika",
"Hunter x Hunter",
210.0,
{
"tini": 2.5,
"nefes": 0.1,
"parlak": 0.0
}
],
[
"hisoka-morow",
"Hisoka Morow",
"Hunter x Hunter",
130.0,
{
"tini": 0.0,
"nefes": 0.3,
"parlak": 0.05
}
],
[
"lelouch-lamperouge",
"Lelouch Lamperouge",
"Code Geass",
130.0,
{
"tini": -0.5,
"nefes": 0.1,
"parlak": 0.05
}
],
[
"c-c",
"C.C.",
"Code Geass",
210.0,
{
"tini": 2.5,
"nefes": 0.2,
"parlak": -0.15
}
],
[
"spike-spiegel",
"Spike Spiegel",
"Cowboy Bebop",
105.0,
{
"tini": -1.5,
"nefes": 0.18,
"parlak": -0.1
}
],
[
"faye-valentine",
"Faye Valentine",
"Cowboy Bebop",
205.0,
{
"tini": 2.0,
"nefes": 0.18,
"parlak": 0.0
}
],
[
"shinji-ikari",
"Shinji Ikari",
"Neon Genesis Evangelion",
230.0,
{
"tini": 3.0,
"nefes": 0.2,
"parlak": -0.05
}
],
[
"rei-ayanami",
"Rei Ayanami",
"Neon Genesis Evangelion",
215.0,
{
"tini": 3.5,
"nefes": 0.38,
"parlak": -0.3
}
],
[
"asuka-langley",
"Asuka Langley",
"Neon Genesis Evangelion",
280.0,
{
"tini": 4.0,
"nefes": 0.05,
"parlak": 0.35
}
],
[
"misato-katsuragi",
"Misato Katsuragi",
"Neon Genesis Evangelion",
230.0,
{
"tini": 2.5,
"nefes": 0.08,
"parlak": 0.1
}
],
[
"usagi-tsukino",
"Usagi Tsukino",
"Sailor Moon",
315.0,
{
"tini": 5.0,
"nefes": 0.08,
"parlak": 0.3
}
],
[
"edogawa-conan",
"Edogawa Conan",
"Detective Conan",
260.0,
{
"tini": 4.0,
"nefes": 0.08,
"parlak": 0.15
}
],
[
"saitama",
"Saitama",
"One Punch Man",
125.0,
{
"tini": -0.5,
"nefes": 0.1,
"parlak": -0.15
}
],
[
"genos",
"Genos",
"One Punch Man",
125.0,
{
"tini": -0.5,
"nefes": 0.06,
"parlak": 0.05,
"metal": 0.08
}
],
[
"tatsumaki",
"Tatsumaki",
"One Punch Man",
290.0,
{
"tini": 5.0,
"nefes": 0.05,
"parlak": 0.35
}
],
[
"shigeo-kageyama",
"Shigeo Kageyama",
"Mob Psycho 100",
175.0,
{
"tini": 1.5,
"nefes": 0.25,
"parlak": -0.3
}
],
[
"reigen-arataka",
"Reigen Arataka",
"Mob Psycho 100",
130.0,
{
"tini": -0.5,
"nefes": 0.08,
"parlak": 0.15
}
],
[
"rem",
"Rem",
"Re:Zero",
270.0,
{
"tini": 4.0,
"nefes": 0.25,
"parlak": 0.0
}
],
[
"emilia",
"Emilia",
"Re:Zero",
275.0,
{
"tini": 4.0,
"nefes": 0.2,
"parlak": 0.05
}
],
[
"subaru-natsuki",
"Subaru Natsuki",
"Re:Zero",
155.0,
{
"tini": 0.5,
"nefes": 0.08,
"parlak": 0.25
}
],
[
"megumin",
"Megumin",
"KonoSuba",
275.0,
{
"tini": 4.5,
"nefes": 0.05,
"parlak": 0.2
}
],
[
"aqua",
"Aqua",
"KonoSuba",
290.0,
{
"tini": 4.0,
"nefes": 0.05,
"parlak": 0.35
}
],
[
"kazuma-sato",
"Kazuma Sato",
"KonoSuba",
145.0,
{
"tini": 0.5,
"nefes": 0.1,
"parlak": 0.15
}
],
[
"asuna-yuuki",
"Asuna Yuuki",
"Sword Art Online",
265.0,
{
"tini": 3.5,
"nefes": 0.15,
"parlak": 0.1
}
],
[
"kirito",
"Kirito",
"Sword Art Online",
140.0,
{
"tini": 0.5,
"nefes": 0.15,
"parlak": -0.05
}
],
[
"zero-two",
"Zero Two",
"Darling in the Franxx",
225.0,
{
"tini": 3.0,
"nefes": 0.28,
"parlak": 0.0
}
],
[
"kaguya-shinomiya",
"Kaguya Shinomiya",
"Kaguya-sama",
250.0,
{
"tini": 3.5,
"nefes": 0.12,
"parlak": 0.05
}
],
[
"chika-fujiwara",
"Chika Fujiwara",
"Kaguya-sama",
320.0,
{
"tini": 5.0,
"nefes": 0.08,
"parlak": 0.25
}
],
[
"anya-forger",
"Anya Forger",
"Spy x Family",
350.0,
{
"tini": 7.0,
"nefes": 0.08,
"parlak": 0.15
}
],
[
"loid-forger",
"Loid Forger",
"Spy x Family",
115.0,
{
"tini": -0.5,
"nefes": 0.12,
"parlak": -0.1
}
],
[
"yor-forger",
"Yor Forger",
"Spy x Family",
245.0,
{
"tini": 3.0,
"nefes": 0.25,
"parlak": 0.0
}
],
[
"denji",
"Denji",
"Chainsaw Man",
150.0,
{
"tini": 0.5,
"nefes": 0.1,
"parlak": 0.25,
"bozulma": 0.05
}
],
[
"power",
"Power",
"Chainsaw Man",
245.0,
{
"tini": 3.0,
"nefes": 0.05,
"parlak": 0.35,
"bozulma": 0.05
}
],
[
"makima",
"Makima",
"Chainsaw Man",
205.0,
{
"tini": 2.5,
"nefes": 0.28,
"parlak": -0.2
}
],
[
"frieren",
"Frieren",
"Frieren",
220.0,
{
"tini": 3.5,
"nefes": 0.25,
"parlak": -0.2
}
],
[
"fern",
"Fern",
"Frieren",
225.0,
{
"tini": 3.0,
"nefes": 0.2,
"parlak": -0.25
}
],
[
"marin-kitagawa",
"Marin Kitagawa",
"My Dress-Up Darling",
255.0,
{
"tini": 3.5,
"nefes": 0.1,
"parlak": 0.25
}
],
[
"violet-evergarden",
"Violet Evergarden",
"Violet Evergarden",
225.0,
{
"tini": 3.5,
"nefes": 0.25,
"parlak": -0.2
}
]
]
};
