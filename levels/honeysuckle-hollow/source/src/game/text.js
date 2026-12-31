// Every word in the game. Vellum writes in the margins of the sheet, at most three short lines. Pip never speaks.
export const V = "Aunt Vellum, in the margin", T = "The teacher's hand";
export const LETTERS = {
  start: [V, ["Hoo! Pip! You have fallen IN, haven't you.", "Everything is real in there. Even you. Look at that tail!"]],
  chain: [V, ["The way home is an honest map. So: first, a ruler.", "Two red flags stand exactly 100 metres apart.", "Walk from one to the other. I'll count your paces."]],
  chained: [V, ["Your legs are a ruler now! That's the first true line.", "See the brass pin on that rock by the camp?", "Hop up, plant it, and sight the giant tree."]],
  ray1: [V, ["You know which WAY the tree is now, but not how FAR.", "So walk to it. Those legs can count."]],
  base: [V, ["A baseline! Everything else hangs from this one.", "Now climb to the pin up here and sight the tall things.", "Where two lines cross, there's a place."]],
  thin: [V, ["Hm. Those two lines cross like closed scissors.", "Sight it again from further to the side."]],
  tri: [V, ["Places! Out of nothing but angles!", "Four jobs left: the brook, the needle,", "the heights, and Emberwood. Any order. They're on your sheet."]],
  pin0: [V, ["There! A survey pin. The mist draws back from it,", "and every ledge around it is on your sheet.", "The high places all want one. You'll have to jump for them."]],
  x0: [V, ["Hoo, an X! That's not my ink.", "Somebody buried a torn corner of the old map there.", "Find the X in the wood and dig with your sword."]],
  corner1: [V, ["The old map! Torn in nine, and hidden.", "Each corner gives a piece of the wood its name back.", "Every pin you plant will show you another X."]],
  corners: [V, ["Nine corners. Lay them edge to edge.", "It was your teacher's first map, Pip.", "They tore it up themselves, and hid it for you to find."]],
  brook0: [V, ["The old sheet drew the brook dead straight. Lazy ink.", "Follow it down to the mere and peg every bend."]],
  brook1: [V, ["There it wriggles!", "See it shuffle when you reach a place you know?", "That's your small mistakes, shared out fairly."]],
  brook2: [V, ["Hoo, look at it go. Every bend, walked by you.", "The brook never read a map in its life.", "Now a map has read the brook."]],
  tower1: [V, ["The lamp's lit. The bed's made. Nobody home.", "Your teacher went on from here, Pip.", "Straight at the ink."]],
  needle0: [V, ["Your needle's gone silly. That rock is iron!", "So how far out is it everywhere else? Ask the sun.", "Plant a stick at the Dial, in the golden meadow."]],
  dial1: [V, ["The sun never lies, it only moves.", "That turned the whole sheet {n} degrees true!", "Er. Pip. The big sundial is looking at you."]],
  gnomon: [V, ["Hoo! The keeper of the hours, bowing to a fox.", "Your north is north now.", "I'd have paid to see it."]],
  high0: [V, ["A flat map is half a map.", "Sight something tall, then Tilt: top first, then foot.", "I'll do the sum."]],
  mere0: [V, ["Nobody's drawn a way out to that pillar.", "Throw the lead line and write down what it says.", "Shallow, shallow, shallow is a road."]],
  hill: [V, ["That hill is on the old sheet with a question mark.", "Take its height, would you?", "...Hills don't usually snore."]],
  hill1: [V, ["PIP. THE HILL STOOD UP."]],
  root: [V, ["He only wanted those hogs out of his oak.", "Cross out the hill, dear.", "Write: Old Rootback. Friend."]],
  high1: [V, ["Heights AND depths. The sheet has a belly now.", "Your teacher took three summers over that.", "Not a word that I told you."]],
  lost: [V, ["Pip? Your mark's gone off the sheet!", "Don't guess. Sight three places you know,", "and draw the lines backwards. You are where they cross."]],
  found: [V, ["THERE you are. Hoo, I had my feathers up.", "Being lost is only a sum you haven't done yet.", "Go on to the Tower."]],
  foundfat: [V, ["Hm. That triangle's too fat to stand in.", "Settle your breath and take the three sights again.", "Far apart is best."]],
  last0: [V, ["Three bearings, three lines, one crossing.", "The Last Acre. That's where the ink came in.", "Take your map, love. It's the only thing it's afraid of."]],
  blot: [V, ["It eats guesses. It chokes on anything true.", "Wait for its heart to show!"]],
  won: [V, ["It's drying. Oh, Pip, it's drying!", "One thing left. A mapmaker signs the sheet."]],
  end: [T, ["If you can read this, the wood is mapped, and not by me.", "I went on past the edge of the paper to see what holds it up.", "Keep the scarf dry. Bring the sheet."]],
};
export const NOTES = {
  oak: [T, ["Began here. A line walked is worth ten imagined.", "Two pegs, one tree, and the wood will do the rest."]],
  thread: [T, ["Halfway. Count your paces, and look up now and then.", "That rushing sound to the north is Threadfall."]],
  mill: [T, ["From this hill you can see your own mistakes.", "Good. Come up here often."]],
  falls: [T, ["The brook does not go where I drew it.", "It never read my map. Follow it. Peg the bends."]],
  needle: [T, ["Iron in the rock! My compass swung like a gate.", "Cross out anything sighted near here."]],
  dial: [T, ["Mark the shadow's tip. Wait. Mark again.", "West to east, every time. From here the ink lies on {b} degrees, true."], 'dial'],
  round: [T, ["A hill that was not here in spring.", "Breathing? The wind, surely."]],
  mere: [T, ["The pillar can be reached dry to the knee,", "from the bank that faces the evening."]],
  isle: [T, ["Kept one boot dry. Proud of that.", "From this pillar the ink lies on {b} degrees, true."], 'isle'],
  tower: [T, ["Nobody home, and the kettle still warm.", "From this door the ink lies on {b} degrees, true. I am going to look."], 'tower'],
  last: [T, ["It came up through a place I guessed at.", "I should have walked it."]],
};
export const HOWTO = {
  pin: ['A survey pin', ['Climb to it. Plant it. The mist opens.', 'Ledges near it are drawn: small ticks point downhill.', 'It mends your hearts, and you wake there.']],
  pace: ['Pacing', ['Count your steps along a known length.', 'After that, your legs are a ruler.']],
  sight: ['A sight', ['Take sights from high up: a pin, a tall top, the lip of a ledge.', 'Hold the hairline on it. Hold still. Mark.', 'You get a line it must stand on.']],
  tri: ['Two sights make a place', ['The same thing, seen from two known places.', 'Where the lines cross, there it is.', 'Wide crossings are sharp. Narrow ones smear.']],
  brook: ['A traverse', ['Walk it and peg the bends.', 'Reach a known place and your error is shared out.']],
  sun: ['True north from a shadow', ['Peg the tip of the shadow. Wait. Peg it again.', 'That line runs west to east.']],
  high: ['Height from two tilts', ['Tilt to the top. Tilt to the foot.', 'With the distance off your map, that is a height.']],
  lead: ['Sounding', ['Throw the lead. Read the line.', 'Small numbers in a row are a way across.']],
  lost: ['Finding yourself', ['Sight three places you know.', 'Draw the lines back. You are where they cross.']],
};
// what the sheet says when a pin goes in
export const PIN_CAP = { camp: 'The camp pin', oak: 'The ledges of the Hollow', thread: 'The walk to Threadfall', round: 'The odd hill, and its ledges', falls: 'The steps of Threadfall', mill: 'The terraces of Mill Down', needle: 'The shelves of the Needles', dial: 'The banks of Honeygold', mere: 'The shores of the mere', isle: 'Pillar Isle', toad: 'The hollows of Toadstool Dell', tower: 'The slopes of Emberwood', last: 'The Last Acre' };
export const CHAPTERS = [null, ['The Baseline', 'pace'], ['Two Sights Make a Place', 'tri'], ["The Brook's True Bends", 'brook'], ['The Lying Needle', 'sun'], ['Heights and Depths', 'high'], ['Lost on Purpose', 'lost'], ['The Last Acre', 'sight']];
export const FOE_TEXT = {
  thornbug: ['Thornbug', 'Lowers its head, then lunges. Step aside.'], puffcap: ['Puffcap', 'Shy. Sneezes when startled.'], glimmerwing: ['Glimmerwing', 'Not cross, only frightened. The flash is worse.'],
  bramblehog: ['Bramblehog', 'Rolls beautifully. Stops badly.'], mosslug: ['Mosslug', 'All house. Soft in front, when it bites.'], snapclaw: ['Snapclaw', 'If the stone has eyes, it is not a stone.'],
  pondskater: ['Pondskater', 'Owns the water. Says so.'], gustling: ['Gustling', 'One big breath. Hold your papers.'], blotling: ['Blotling', 'Ink with opinions. Steals lines.'],
  rootback: ['Old Rootback', 'Not a hill.'], gnomon: ['The Gnomon', 'Keeps the hours. Mind its shadow.'], greatblot: ['The Great Blot', 'Every guess anyone ever inked.'] };
