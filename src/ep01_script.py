"""
Episode 01 - "What If 4,000 Buses Followed You?"
Single source of truth for narration + dialogue. Each line becomes one TTS clip.
fields: id, section, speaker, text, speed, pitch (semitones), pause after (s)
speakers: N narrator, Y you (hero), G grandpa, D driver, C chief, A news anchor, K kid
"""
L = [
# ---------------- COLD OPEN (bridge, sunset) ----------------
("c1", "cold", "N", "Four thousand buses are following you.", 1.05, 0.0, 0.25),
("c2", "cold", "N", "And you can't stop walking.", 0.98, -0.5, 0.15),
("c3", "cold", "N", "If you stop... the whole city stops!", 1.12, 0.8, 0.35),
("c4", "cold", "N", "But this morning, it was just one.", 0.95, -0.3, 0.30),
# ---------------- PROMISE / OPEN LOOPS ----------------
("p1", "promise", "N", "By six o'clock tonight, you will break a forty-year record.", 1.08, 0.3, 0.1),
("p2", "promise", "N", "Or save it.", 0.9, -0.6, 0.35),
("p3", "promise", "N", "Why are they following you? Who is the man with the whistle?", 1.15, 0.6, 0.1),
("p4", "promise", "N", "And what does Grandpa's tiny ticket have to do with any of it?", 1.1, 0.2, 0.4),
# ---------------- WORLD + RULE (kitchen, morning) ----------------
("w1", "world", "N", "Seven a.m. Grandpa is driving his very last shift today.", 1.05, 0.0, 0.1),
("w2", "world", "N", "Forty years on bus forty-two.", 1.0, -0.2, 0.1),
("w3", "world", "G", "Never late. Not once.", 0.9, 0.0, 0.25),
("w4", "world", "N", "People joke that his first bus was pulled by horses. And honestly? The first city buses really were.", 1.12, 0.4, 0.3),
("w5", "world", "N", "He punches a little star into your bus ticket.", 1.0, 0.0, 0.05),
("w6", "world", "G", "For luck.", 0.85, 0.0, 0.15),
("w7", "world", "N", "Then he honks goodbye. Beep, beep, beeeep. Two short, one long. It means, I'm home.", 1.02, 0.2, 0.15),
("w8", "world", "G", "Every bus knows its way home.", 0.88, 0.0, 0.4),
("w9", "world", "N", "You step outside. A bus stops right in front of you.", 1.05, 0.2, 0.1),
("w10", "world", "N", "You walk. It follows.", 1.0, 0.0, 0.1),
("w11", "world", "N", "You stop. It stops.", 1.0, -0.3, 0.1),
("w12", "world", "Y", "Uh... hi?", 1.0, 0.0, 0.1),
("w13", "world", "D", "Sorry, kid. Just following.", 1.0, 0.0, 0.3),
("w14", "world", "N", "Here is the rule. Every bus that sees you follows you. Five meters behind. At your speed.", 1.12, 0.3, 0.1),
("w15", "world", "N", "They don't listen. And they never, ever let you ride.", 1.05, -0.2, 0.3),
# ---------------- ESCALATION LADDER ----------------
("e1", "ladder", "N", "By the bakery, it's seven buses.", 1.1, 0.3, 0.1),
("e2", "ladder", "N", "The baker sells more bread in ten minutes than in a whole week.", 1.12, 0.5, 0.2),
("e3", "ladder", "N", "A city bus weighs about twelve tonnes. That's two elephants. Seven buses is fourteen elephants, tiptoeing behind a kid.", 1.15, 0.4, 0.3),
("e4", "ladder", "N", "At the park, it's fifty-eight.", 1.15, 0.6, 0.1),
("e5", "ladder", "N", "You walk in a circle. They drive in a circle.", 1.1, 0.4, 0.05),
("e6", "ladder", "N", "Congratulations. You just built the biggest merry-go-round in history.", 1.1, 0.8, 0.1),
("e7", "ladder", "K", "Cool!", 1.0, 0.0, 0.25),
("e8", "ladder", "N", "And it gets crazier.", 1.0, -0.5, 0.3),
("e9", "ladder", "N", "By noon, six hundred buses. Every street you turn into becomes a bus street.", 1.18, 0.7, 0.2),
("e10", "ladder", "N", "Quick stop. Well, you can't stop. But you can subscribe. It weighs a lot less than a bus.", 1.15, 0.6, 0.35),
# ---------------- GREATER FORCE + TWIST ----------------
("t1", "twist", "A", "Breaking news. Buses. Everywhere.", 1.0, 0.0, 0.2),
("t2", "twist", "N", "Then you hear the whistle.", 0.95, -0.4, 0.15),
("t3", "twist", "N", "Chief Bram, the head of city traffic. He blows his whistle before every sentence.", 1.1, 0.3, 0.1),
("t4", "twist", "C", "Stand. Still.", 0.9, 0.0, 0.3),
("t5", "twist", "N", "So you stop.", 0.92, -0.5, 0.2),
("t6", "twist", "N", "Here's the thing about traffic. When one bus brakes, the one behind brakes harder. Then the next. The stop travels backwards like a wave.", 1.08, 0.0, 0.15),
("t7", "twist", "N", "Scientists call it a phantom traffic jam. And yours is four thousand buses long.", 1.1, 0.3, 0.3),
("t8", "twist", "N", "Every bus is frozen. Every road is blocked. And somewhere in the middle of it all...", 1.0, -0.3, 0.15),
("t9", "twist", "N", "Bus forty-two.", 0.85, -0.8, 0.5),
# ---------------- LOW POINT + CHOICE (bridge) ----------------
("l1", "low", "N", "Five p.m. One hour left. Grandpa has never been late. Not once.", 0.92, -0.6, 0.2),
("l2", "low", "N", "And because of you, he's about to be.", 0.88, -0.8, 1.6),
("l3", "low", "N", "Grandpa climbs out of his stuck bus. He walks all the way to you, and sits down.", 0.9, -0.5, 0.3),
("l3b", "low", "G", "You kept my ticket. One star means last stop. Two stars means home.", 0.86, 0.0, 0.3),
("l3c", "low", "N", "So that's it. Every bus that sees your star thinks you are its last stop.", 1.05, 0.2, 0.3),
("l4", "low", "G", "Every bus knows its way home.", 0.85, 0.0, 0.5),
("l5", "low", "N", "And then you get it. They follow you. So you can lead them out of the way. All of them.", 1.05, 0.3, 0.2),
("l6", "low", "Y", "Follow me.", 0.95, 0.0, 0.3),
("l7", "low", "N", "Eight kilometers to the bus depot. Sixty minutes. You walk about five kilometers an hour.", 1.12, 0.3, 0.1),
("l8", "low", "N", "Walking won't make it. And no bus will let you ride.", 1.0, -0.3, 0.15),
("l9", "low", "N", "So you run.", 1.05, 0.6, 0.4),
# ---------------- CLIMAX ----------------
("x1", "climax", "N", "Over the bridge. Through the market. Past the bakery. Four thousand buses behind you, and every road you leave is empty.", 1.2, 0.8, 0.2),
("x2", "climax", "C", "Stop!", 1.0, 0.0, 0.1),
("x3", "climax", "N", "Chief Bram blocks the road. But you don't stop. You run circles around him.", 1.18, 0.6, 0.05),
("x4", "climax", "N", "Four thousand buses, circling one very dizzy man.", 1.15, 0.7, 0.25),
("x5", "climax", "N", "Five fifty-nine. The depot. Four thousand buses roll in behind you.", 1.2, 0.9, 0.2),
("x6", "climax", "N", "And through the empty streets, one bus is coming.", 1.0, 0.3, 0.5),
("x7", "climax", "N", "Six o'clock. Bus forty-two pulls into its last stop.", 0.95, 0.2, 0.3),
("x8", "climax", "N", "Forty years. Never late.", 0.9, 0.0, 0.3),
("x8b", "climax", "N", "His first bus was pulled by horses. His last one was cleared by you.", 1.0, 0.2, 0.4),
("x9", "climax", "N", "Then four thousand buses do something buses really can do. They kneel, lowering themselves the way they do for people stepping on. Eight thousand elephants of bus, bowing to Grandpa.", 1.05, 0.3, 0.3),
("x10", "climax", "N", "Beep. Beep. Beeeep.", 0.95, 0.4, 0.6),
# ---------------- ENDING ----------------
("z1", "end", "N", "You hand Grandpa his lucky ticket. He punches one more star.", 1.0, 0.0, 0.1),
("z2", "end", "G", "Two stars. You're all home.", 0.88, 0.0, 0.3),
("z3", "end", "N", "The buses stop following. They don't need you anymore. Every bus knows its way home.", 1.0, -0.2, 0.3),
("z4", "end", "N", "Tomorrow, you take the bus. Just one.", 1.0, 0.3, 0.35),
("z5", "end", "N", "If four thousand of anything followed you for a day, what would you pick? Tell me in the comments.", 1.12, 0.5, 0.15),
("z6", "end", "N", "Next time: what if every cat in the city thought you were its owner?", 1.1, 0.6, 0.6),
]

VOICES = {
    "N": ("am_puck", 0.0),      # narrator: young, bright male
    "Y": ("am_liam", 2.5),      # you (kid) - pitched up
    "G": ("bm_george", -2.0),   # grandpa - warm, lower
    "D": ("am_fenrir", 0.0),    # bus driver
    "C": ("bm_lewis", -1.5),    # chief Bram
    "A": ("am_michael", 0.0),   # news anchor
    "K": ("am_puck", 4.0),      # kid in crowd
}
