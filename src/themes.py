"""The coding frame (codebook): every theme's definition and keyword rules.

Same idea as Boolean coding rules for open-ended survey answers, written as
regular expressions. Each theme has:
  id / label / definition    what the theme means (shown in the README and dashboard)
  level1                     the broader group (2-level framework)
  polarity                   'pain' (complaint), 'praise', or 'context'
  journey                    where in the purchase journey the theme happens
  categories                 None = all categories, else only these
  include                    phrases that signal the theme; an entry can be
                             (pattern, [categories]) to limit that phrase
  mask                       phrases blanked out BEFORE matching, mainly negations
                             (e.g. 'no bad smell' must not count as 'bad smell')
  include_raw                optional phrases matched on the un-masked text

Text is lower-cased and missing apostrophes are restored ("dont" -> "don't")
before matching (see normalize()). Built from reading 200 negative + 100
positive sampled reviews, then tuned on hand-checked validation samples.
"""
import re

# Reusable building blocks
NEG = (r"(?:doesn't|does not|didn't|did not|don't|do not|won't|will not|wouldn't|would not|"
       r"can't|cannot|can not|couldn't|could not|isn't|is not|wasn't|was not|aren't|are not|"
       r"weren't|were not|never|no longer|not|barely|hardly|fails? to|failed to|unable to)")
PET = (r"(?:dogs?|cats?|pups?|pupp(?:y|ies)|kitt(?:y|ies|en|ens)|fur ?bab(?:y|ies)|babies|"
       r"boys?|girls?|he|she|they|both|all|him|her|them)")
W = r"(?:[\w'-]+\s+)"            # one filler word
PESTS = r"(?:fleas?|ticks?|mosquito(?:e?s)?|lice|mites|eggs|larvae)"
ODOR = r"(?:odou?rs?|smells?|stinks?|stench|ammonia|urine smell)"
CONTAINER = r"(?:box|boxes|bags?|cans?|package|packages|packaging|containers?|cartons?|case|cases|lids?|seals?|tubs?|bottles?|jugs?|pails?)"

THEMES = [
    # ================================ PAIN POINTS =================================
    dict(id="pet_rejects", label="Pet refuses it (won't eat / won't use)",
         level1="Pet health & acceptance", polarity="pain", journey="3 First use", categories=None,
         definition="The pet refuses the product: won't eat the food, turns its nose up, "
                    "or (litter) won't use the box.",
         include=[
             (rf"\b(?:won't|wouldn't|will not|would not|refuses? to|refused to|refusing to|doesn't|does not|didn't|did not|never)\s+(?:even\s+)?(?:eat|touch)\b", ["Dog Food", "Cat Litter"]),
             (r"\b(?:won't|wouldn't|will not|would not|refuses? to|refused to)\s+(?:eat|take|swallow)\s+(?:the |it |this |these )?(?:pills?|tablets?|chews?)\b", ["Flea & Tick"]),
             r"\bturn(?:s|ed|ing)?\s+(?:up\s+)?(?:his|her|their|its|the|up)?\s*noses?\b",
             r"\bnose(?:s)? (?:up|in the air)\b",
             r"\b(?:refuse[sd]?|refusing) (?:it|this|them|the food|to)\b",
             rf"\b{PET}\s+{W}{{0,2}}(?:hates?|hated|dislikes?|disliked|won't touch)\b",
             rf"\b{PET}\s+{W}{{0,2}}(?:doesn't|did not|didn't|does not)\s+(?:seem to\s+)?like\s+(?:it|this|them|these|the (?:taste|flavou?r|food|smell|litter|texture|kibble|treats?|cans?))\b",
             rf"\b{PET}\s+(?:is |was |are |were |seems? |seemed )?(?:not|isn't|wasn't|aren't|weren't|never)\s+(?:interested|a fan|eating it|into it|eating)\b",
             r"\bsniff(?:s|ed)?\s+(?:at\s+)?it\s+and\s+(?:walk|walked|walks|turn|turned|left)\b",
             r"\bspits? (?:it|them) out\b|\bspat (?:it|them) out\b",
             r"\b(?:leaves?|left) (?:it|them)? ?(?:in (?:the|her|his|their) bowl|untouched|uneaten)\b",
             r"\b(?:would|will) rather (?:starve|go hungry)\b",
             r"\b(?:won't|wouldn't|would not|will not) (?:even )?(?:take|try) (?:a|one|another) (?:bite|lick)\b",
             (rf"\b(?:cats?|kitt(?:y|ies|en|ens)|she|he|they)\s+(?:won't|wouldn't|will not|would not|refuses? to|refused to|doesn't|does not|didn't|did not)\s+(?:even\s+)?(?:use|go in|get in|step in|go near|go into)\b", ["Cat Litter"]),
             (r"\b(?:peeing|pooping|peed|pooped|urinating|going|pees|poops) (?:outside|next to|beside|on the floor|on the rug|on the carpet|everywhere|around) (?:the )?(?:box|litter box)?\b", ["Cat Litter"]),
         ],
         mask=[r"\b(?:won't|will not|wouldn't|would not|refuses? to|doesn't|does not|didn't)\s+(?:even\s+)?eat\s+(?:anything|any other|other|another|anything else|any|her (?:dinner|food|meal)s? without|his (?:dinner|food|meal)s? without|without)\b",
               r"\bnever\s+(?:\w+\s+)?turns?\s+(?:his |her |their |its )?noses?\b",
               r"\b(?:doesn't|does not|don't|didn't) eat (?:much|a lot|very much|a lot anyway|much anyway)\b",
               r"\b(?:won't|wouldn't|will not|refuses? to|refused to)\s+(?:eat|touch)\s+(?:his|her|their|the|other|another|any other|regular|dry|any)\s+(?:[\w'-]+\s+){0,4}(?:but|unless|until|without|except|so)\b",
               r"\brefuses? to switch\b|\bstopped (?:peeing|pooping|going) outside\b"]),
    dict(id="digestive_upset", label="Vomiting, diarrhea or upset stomach",
         level1="Pet health & acceptance", polarity="pain", journey="3 First use", categories=None,
         definition="Digestive problems after using the product: vomiting, diarrhea, loose or "
                    "bloody stool, gas, upset stomach.",
         include=[
             r"\bvomit\w*", r"\bthrow(?:s|ing)?(?: it)? up\b|\bthrew(?: it)? up\b|\bthrown up\b",
             r"\bpuk(?:e|ed|es|ing)\b", r"\bdiar+h?o?e+a\b|\bdiarr?hea\b|\bdia?rr?h?ea\b|\bdiahr+ea\b|\bdiareah\b",
             r"\b(?:loose|runny|soft|watery|bloody|mucus|mushy) (?:stools?|poops?|poo|bowels?|bowel movements?|bms?)\b",
             r"\bupset (?:stomach|tummy|stomachs|tummies)\b|\b(?:stomach|tummy|gi|digestive) (?:issues?|problems?|upset|aches?|troubles?|distress)\b",
             r"\bgass(?:y|iness)\b|\b(?:bad|terrible|horrible|awful|smelly) gas\b|\bthe runs\b|\bdry heav\w*",
         ],
         mask=[
             r"\bsensitive (?:skin (?:and|&) )?(?:stomach|tummy|stomachs|tummies)\b",
             rf"\b(?:no|without|stopped|no more|less|fewer|any)\s+{W}?(?:vomit\w*|diarr?h\w*|throwing up|upset stomach|stomach (?:issues?|problems?|upset)|tummy (?:issues?|troubles?)|loose stools?|gas)\b",
             r"\b(?:helps?|helped|cured|fixed|solved|resolved|settled|calmed|good for|great for)\s+(?:[\w'-]+\s+){0,3}(?:diarr?h\w*|vomit\w*|stomach|tummy|gi)\b",
             r"\b(?:stomach|tummy|gi|digestive) (?:issues?|problems?|troubles?)\s+(?:[\w'-]+\s+){0,2}(?:gone|resolved|cleared|better|improved|went away|stopped|solved|disappeared)\b",
             r"\b(?:doesn't|does not|didn't|did not|never|won't)\s+(?:give|gave|cause|causes|caused|upset)\s+(?:\w+\s+){0,3}(?:diarr?h\w*|vomit\w*|loose stools?|runny stools?|upset stomach|stomach|tummy|gas)\b",
             r"\bno (?:problems?|issues?|trouble)\s+(?:with\s+)?(?:\w+\s+)?(?:diarr?h\w*|vomit\w*|loose stools?|runny stools?|upset stomach|stomach|tummy|gas)\b",
             r"\bnever\s+(?:\w+\s+){0,3}(?:diarr?h\w*|vomit\w*|threw up|thrown up|thrown|upset stomach|stomach (?:issues?|problems?|upset)|loose stools?|gas)\b",
             r"\b(?:has not|hasn't|have not|haven't|no one|nobody|none of them|neither)\s+(?:\w+\s+){0,2}(?:thrown up|threw up|vomited|had diarr?h\w*|had (?:an )?upset stomach)\b",
             r"\b(?:solved|fixed|cured|helped|resolved|cleared up)\s+(?:his |her |their |my \w+'s |the |our )?(?:digestive|stomach|tummy|gi)\s+(?:problems?|issues?|troubles?)\b",
             r"\bif (?:your|my|a) (?:\w+\s+){0,3}(?:throws up|vomits|has diarr?h\w*|has (?:a )?sensitive)\b",
             r"\b(?:great|good|perfect|ideal|best|works?|helps?|helped|formulated|made)\s+(?:\w+\s+){0,2}(?:for|with)\s+(?:\w+\s+){0,2}(?:digestive|stomach|tummy|gi|sensitive)\s+(?:problems?|issues?|troubles?|stomachs?|tummies|systems?)\b",
             r"\b(?:make|made|makes|making)\s+(?:me|us|you)\s+(?:want to\s+)?(?:throw up|vomit|gag|puke|sick)\b",
             r"\b(?:occasional|chronic|frequent|constant|recurring|ongoing|on and off)\s+(?:bouts of\s+)?(?:diarr?h\w*|vomit\w*|loose stools?|upset stomachs?|stomach (?:issues?|problems?))\b",
             r"\b(?:struggles?|struggled|struggling|suffers?|suffered|suffering|prone|history)\s+(?:with|from|to|of)\s+(?:\w+\s+){0,2}(?:diarr?h\w*|vomit\w*|loose stools?|upset stomach|stomach (?:issues?|problems?)|gi (?:issues?|problems?))\b",
         ]),
    dict(id="got_sick", label="Pet got sick, needed the vet, or died",
         level1="Pet health & acceptance", polarity="pain", journey="3 First use", categories=None,
         definition="General illness linked to the product: sick, lethargic, seizures, vet or ER "
                    "visit, organ problems, death.",
         include=[
             r"\b(?:got|get|gets|getting|became|become|becomes|was|were|been|is|are|feel|felt|feeling|be) (?:really |very |so |extremely |violently )?(?:sick|ill)\b",
             r"\bmade (?:him|her|them|it|my \w+|our \w+|both|all|\w+ of (?:my|our) \w+)(?: \w+)? (?:very |so |really |extremely )?(?:sick|ill)\b",
             r"\bletharg\w*", r"\bseizures?\b|\bconvuls\w*|\btremors?\b|\btwitch(?:ing|es)\b",
             r"\bdrool(?:ing|ed)?\b|\bfoam\w* at the mouth\b",
             r"\b(?:emergency|e\.?r\.? visit|animal hospital|hospitali[sz]\w*|vet bills?|emergency vet|urgent care)\b",
             r"\b(?:took|take|taken|rushed|rush|bring|brought|taking) (?:him|her|them|it|my \w+|our \w+|both) (?:\w+ )?to (?:the )?(?:vet|er|emergency|hospital|animal hospital)\b",
             r"\b(?:died|passed away|death|deaths|put (?:him|her|them) down|put to sleep|euthani[sz]\w*|killed (?:my|our|him|her|them|a dog|a cat|pets?))\b",
             r"\bpoison(?:ed|ing|ous)?\b",
             r"\b(?:kidney|liver|thyroid|neurolog\w*|pancrea\w*) (?:failure|damage|problems?|issues?|disease|levels?|values?)\b|\bpancreatitis\b",
         ],
         mask=[
             r"\b(?:sick|tired) (?:of|and tired)\b",
             r"\b(?:did not|didn't|does not|doesn't|never|no|not|without|won't)\s+(?:\w+\s+){0,4}(?:sick|ill|drool\w*|letharg\w*|seizures?)\b",
             r"\b(?:never|not|wasn't|isn't|weren't|didn't|no|without)\s+(?:\w+\s+)?(?:gotten |got |been |getting |get |become )?(?:sick|ill)\b",
             r"\b(?:sick|ill|elderly|old|senior|ailing|diabetic) (?:dog|dogs|cat|cats|pup|puppy|kitty|baby|boy|girl)\b",
             r"\bkilled (?:the|all|every|any|those|these|most|them|off|fleas?|ticks?)\b",
             rf"\bdead {PESTS}\b|\b{PESTS} (?:died|dying|dead)\b",
         ]),
    dict(id="skin_reaction", label="Skin reaction, hair loss or itching",
         level1="Pet health & acceptance", polarity="pain", journey="3 First use", categories=None,
         definition="Skin or coat reaction: rash, burns, sores, redness, hair loss at the "
                    "application site, itching or an allergic reaction.",
         include=[
             r"\brash(?:es)?\b", r"\b(?:chemical )?burn(?:s|ed|t|ing)?\b",
             r"\b(?:hair|fur) (?:loss|is falling|fell|falling|came|coming|fall)(?: out| off)?\b|\blost (?:his|her|their|its|some|patches of)? ?(?:hair|fur)\b|\b(?:losing|missing) (?:patches of )?(?:hair|fur)\b",
             r"\bbald (?:spots?|patch(?:es)?)\b",
             r"\b(?:sores?|scabs?|blisters?|lesions?|welts?|hives|hot spots?|pustules?|oozing)\b",
             r"\b(?:red|irritated|raw|inflamed|swollen|bloody) (?:skin|spots?|patch(?:es)?|areas?|neck|bumps?)\b",
             r"\b(?:skin|allergic) (?:reactions?|irritation|issues?|problems?|infections?)\b",
             r"\b(?:bad|terrible|horrible|awful|severe|adverse|serious) reactions?\b|\b(?:had|has|have|having|caused?|causing) (?:a |an )?(?:\w+ )?reactions?\b",
             r"\b(?:itchy|itching|itches|scratching|scratches|scratched|licking|chewing|biting) (?:like crazy|more|constantly|non[- ]?stop|all the time|even more|so much|his skin|her skin|raw|herself|himself|themselves|at (?:his|her|their|the) (?:skin|neck|paws|feet))\b",
             r"\ballergic (?:reaction|to (?:it|this|the))\b|\b(?:had|has|have|having|caused|causes|cause|developed|gave (?:him|her|them)) (?:an? )?(?:allergic|allergy|allergies)\b",
         ],
         mask=[
             rf"\b(?:no|without|didn't|did not|never|no more|stopped|less|isn't|wasn't|not|any)\s+{W}{{0,3}}(?:itch\w*|scratch\w*|reactions?|rash\w*|irritation|hair loss|burn\w*|sores?|skin (?:issues?|problems?))\b",
             rf"\b(?:{PESTS}|bites?|infest\w*)\s+(?:\w+\s+){{0,6}}(?:itch\w*|scratch\w*|licking|biting)\b|\b(?:itch\w*|scratch\w*|licking|biting)\s+(?:\w+\s+){{0,4}}(?:from|because of|due to)\s+(?:the\s+)?{PESTS}\b",
             r"\bgentle (?:on|to) (?:the |his |her |their )?skin\b",
             r"\b(?:sun|freezer|money to) burn\b",
             r"\b(?:great|good|perfect|best|helps?|helped|ideal|works?)\s+(?:\w+\s+){0,2}(?:for|with)\s+(?:\w+\s+)?(?:skin|allerg\w+|itch\w*|rash\w*|coat)\b",
             r"\bused to (?:get|have)\s+(?:\w+\s+){0,2}(?:rash\w*|hot spots?|itch\w*|skin)\b",
         ]),
    dict(id="ineffective", label="Doesn't work (fleas / ticks remain)",
         level1="Product performance", polarity="pain", journey="3 First use", categories=["Flea & Tick"],
         definition="The treatment does not kill or prevent fleas/ticks: pests still present, "
                    "came back quickly, no effect.",
         include=[
             rf"\b{NEG}\s+(?:seem to |seem to |really |even |actually |appear to |ever |do a thing to |work to )?(?:work|works|working|worked|kill|killing|help|helping|helped|repel|prevent|protect|do (?:anything|a thing|much|squat|nothing|the job|the trick|it)|get rid)\b",
             r"\b(?:did|does|do) (?:absolutely |literally |pretty much |basically )?nothing\b",
             rf"\bstill (?:have|has|had|got|having|get|gets|getting|see|seeing|saw|found|finding|find|covered|infested|scratching|itching|biting|crawling|jumping|alive|picking up|bringing)\b",
             rf"\b{PESTS} (?:are |were |is |was )?(?:still|back|came back|coming back|returned|everywhere|all over|crawling|alive|thriving|survived|jumping|multiplying|within)\b",
             r"\b(?:ineffective|useless|worthless|not effective|no effect|zero effect|no difference|no change|not effective)\b",
             r"\b(?:still|got|became|re-?|again) ?infested\b|\binfested again\b",
             rf"\b(?:found|finding|saw|seeing|pulled|removed|picked) (?:a |another |more |several |dozens of |\d+ |live |lots of |tons of |this |these |many )(?:live )?{PESTS}\b",
             r"\bno (?:me |les |le )?(?:funciona|funcionó|funciono|sirve|sirvió|sirvio|mata|mató|mato|hace nada|hizo nada|ayudó|ayudo)\b|\b(?:sigue|siguen|todavía|todavia|aún|aun)\s+(?:\w+\s+)?(?:tiene|tienen|con)\s+(?:\w+\s+)?pulgas\b",
         ],
         mask=[r"\b(?:works?|worked) (?:great|well|perfectly|wonders|like a charm)\b"]),
    dict(id="odor_control_fail", label="Doesn't control litter-box odor",
         level1="Product performance", polarity="pain", journey="3 First use", categories=["Cat Litter"],
         definition="The litter does not contain urine/feces odor: ammonia, house smells like the box.",
         include=[
             rf"\b{NEG}\s+(?:really |even |completely |fully |seem to |do much to )?(?:control|mask|hide|cover|eliminate|neutrali[sz]e|absorb|trap|lock(?: in)?|contain|help with|get rid of|stop|hold|do anything (?:for|about|with))\s+{W}{{0,2}}{ODOR}\b",
             r"\b(?:odou?r|smell) control (?:is |was )?(?:not|non[- ]?existent|terrible|horrible|awful|bad|poor|lacking|weak|zero|nil|a joke|lousy|minimal)\b",
             r"\b(?:no|zero|poor|bad|terrible|horrible|awful|weak|lousy|little|minimal) (?:odou?r|smell) control\b",
             r"\b(?:smells?|smelled|stinks?|stunk|reeks?|reeked|smelling) (?:like|of) (?:urine|pee|piss|ammonia|cat (?:pee|urine|piss|poop|box)|poop|feces|litter box|a litter box|a dirty)\b",
             r"\b(?:strong|bad|terrible|horrible|awful|overpowering|lingering|constant|unbearable|nasty|foul)\s+(?:urine|pee|cat|litter box|box|ammonia|poop)\s+(?:smell|odou?r|stench)\b|\b(?:smell|odou?r|stench) of (?:urine|pee|ammonia|cat pee|poop)\b",
             r"\bammonia\b",
             r"\b(?:house|home|room|apartment|bathroom|laundry room|basement|garage|condo|whole house|entire house|living room|litter box|box|bedroom|closet)\s+(?:\w+\s+){0,2}(?:smells|smelled|stinks|stunk|reeks|reeked|smelling|is (?:so |really |very )?(?:stinky|smelly))\b(?!\s+(?:like|of)\s+(?:\w+\s+){0,2}(?:febreeze|febreze|perfume|scent|fragrance|lavender|flowers|chemicals?|gain|glade|pine|wood|fresh|clean|nice|good|great|cedar|baby powder))(?!\s+(?:so |very |really )?(?:fresh|clean|nice|good|great|amazing|wonderful))",
             r"\b(?:smell|odou?r|stench)\s+(?:is|was|gets|got|becomes|became)\s+(?:so |really |very |absolutely |just )?(?:suffocating|unbearable|overwhelming|horrible|terrible|awful|atrocious|disgusting|nasty|strong|bad)\b",
             r"\b(?:can|could) (?:still )?smell (?:it|the (?:box|litter|litter box|urine|pee|poop|cat))\b",
             r"\b(?:not|doesn't|does not|didn't|did not) work (?:well |very well |at all )?(?:for|on|with) (?:\w+ )?(?:odou?rs?|smells?)(?: control)?\b",
             r"\b(?:urine|pee|cat|poop|box) (?:smell|odou?r|stench)\s+(?:\w+\s+){0,3}(?:horrible|terrible|awful|unbearable|overwhelming|strong|nasty|atrocious)\b|\b(?:it |box |litter )?(?:smelled|stunk|started to smell|starts to smell) (?:after|within|once|by)\b",
             r"\b(?:still|really|so|very|always) (?:stinks|smelly|stinky)\b",
         ],
         mask=[
             rf"\b(?:no|zero|without|never|little|minimal|hardly any|barely any|no more)\s+{W}{{0,2}}(?:stinky|smelly|stink|smell|odou?r|ammonia)s?\b",
             r"\b(?:smells?|smelling|smelled) (?:so |very |really )?(?:fresh|clean|good|great|nice|amazing|wonderful|lovely|better)\b",
             r"\b(?:eliminates?|eliminated|controls?|kills?|neutrali[sz]es?|absorbs?|masks?|traps?|locks?|keeps?)\s+(?:the |any |all )?(?:ammonia|urine smell|pee smell|litter box smells?|box smells?|odou?rs?|smells?)\b",
             r"\b(?:doesn't|does not|don't|didn't|never|won't|isn't|wasn't|not|no longer)\s+(?:even\s+|really\s+)?(?:stink|stinks|stinky|smell|smells|smelly|reek|reeks)\b",
             r"\b(?:doesn't|does not|don't|didn't|won't|never|no longer|not)\s+(?:\w+\s+){0,3}(?:house|home|room|apartment|place)\s+(?:smell|stink|reek)\w*\b",
             r"\bstinky (?:job|task|business|chore|work|duty)\b",
             r"\b(?:prefer|rather)\s+(?:\w+\s+){0,5}(?:smell\w*|stink\w*)\s+(?:of|like)\s+\w+",
             r"\b(?:odou?r|smell)\s+(?:\w+\s+){0,2}(?:practically |virtually |almost )?(?:non[- ]?existent|gone|eliminated|under control)\b",
         ]),
    dict(id="dusty", label="Dusty litter",
         level1="Product performance", polarity="pain", journey="3 First use", categories=["Cat Litter"],
         definition="The litter creates dust when poured or used (often contradicting a 'low dust' claim).",
         include=[r"\bdust(?:y|iest|ier|ing)?\b", r"\bdust (?:clouds?|plumes?)\b|\b(?:clouds?|plumes?) of dust\b", r"\bpowder(?:y)?\b",
                  r"\b(?:large|huge|big|giant|massive|white|grey|gray)\s+clouds?\b|\bclouds? (?:are|were|is|was) (?:created|formed|kicked up)\b"],
         mask=[
             r"\b(?:no|low|lowest|little|less|zero|minimal|hardly any|not much|barely any|without|virtually no|almost no|99(?:\.9)?%|reduced|free of|minimum|very little|not a lot of|lower|least)\s+(?:\w+\s+){0,3}dust(?:y)?\b",
             r"\bdust[- ]?(?:free|less)\b",
             r"\b(?:not|isn't|wasn't|never|n't)\s+(?:very |too |that |overly |at all )?dusty\b",
             r"\b(?:doesn't|does not|don't|didn't|isn't|wasn't|never|won't|not)\s+(?:\w+\s+){0,4}(?:dust|dusty)\b",
             r"\b(?:less|not as|no more)\s+dusty\b|\bdust(?:y)?\s+(?:\w+\s+){0,2}than\b|\bthan\s+(?:\w+\s+){0,3}dust(?:y)?\b",
             r"\bcloud control\b",
             r"\b(?:used to use|switched from|compared to|unlike|our old|my old|previous|the other|other brands?|that brand|clay litters?|regular litter)\s+(?:[\w&'-]+\s+){0,6}(?:dust(?:y|ier|iest)?)\b",
             r"\b(?:doesn't|does not|didn't|did not|don't|no)\s+(?:\w+\s+){0,8}(?:clouds? of dust|dust clouds?)\b",
         ],
         include_raw=[
             r"\b(?:dust[- ]?free|low[- ]?dust|no[- ]?dust|99(?:\.9)?% dust[- ]?free|less dust)\b[^.!?]{0,50}\b(?:lie|lies|joke|false|not true|laughable|hardly|lol|my foot|yeah right|ha)\b",
             r"\b(?:not|isn't|wasn't|is not|was not|definitely not|far from|anything but|hardly)\s+(?:\w+\s+)?(?:dust[- ]?free|low[- ]?dust)\b",
         ]),
    dict(id="tracking_mess", label="Tracks everywhere / messy",
         level1="Product performance", polarity="pain", journey="3 First use", categories=["Cat Litter"],
         definition="Litter is carried out of the box on paws, sticks to fur, ends up all over the floor.",
         include=[
             r"\b(?:track|tracks|tracked|tracking)\b",
             r"\b(?:sticks?|stuck|clings?|clung|clinging|sticking) to (?:\w+ ){0,2}(?:paws|feet|fur|toes|pads|floor|hair|socks|carpet)\b",
             r"\b(?:all over|everywhere|throughout) (?:the |my |our )?(?:house|floors?|apartment|home|bathroom|room|carpet|bed|place|rugs?|laundry room)\b",
             r"\b(?:litter|it|pieces|pellets|granules|bits|crumbs) (?:\w+ )?everywhere\b",
             r"\bmess(?:y|iest|ier)\b|\b(?:makes?|made|leaves?|left|creates?|such a|huge|big)\s+(?:a\s+)?mess\s+(?:all over|everywhere|on the floor|outside|around)\b",
         ],
         mask=[
             r"\b(?:no|low|little|less|zero|minimal|hardly any|not much|barely any|without|virtually no|almost no|reduced|very little|lower|least|minimum)\s+(?:\w+\s+)?(?:tracking|mess|messy)\b",
             r"\b(?:doesn't|does not|don't|didn't|won't|never|not|no longer)\s+(?:\w+\s+)?(?:get|gets|go|end up|spread|scatter)\w*\s+(?:\w+\s+){0,2}(?:tracked|all over|everywhere)\b(?:\s+(?:the |my |our )?\w+)?",
             r"\blow[- ]?track(?:ing)?\b",
             rf"\b(?:doesn't|does not|don't|didn't|won't|never|not|n't|no longer)\s+(?:\w+\s+)?(?:track|tracks|tracking|tracked|stick|stuck|sticks|cling)\b(?:\s+(?:\w+\s+){{0,3}}(?:all over|everywhere|around|through)\s+(?:the |my |our )?\w+)?",
             r"\bkeep(?:s|ing)? track\b|\bon track\b|\btrack record\b|\btracking (?:number|info\w*)\b|\btracked (?:the )?(?:package|order|delivery)\b",
         ],
         include_raw=[
             r"\blow[- ]?tracking\b[^.!?]{0,50}\b(?:lie|lies|joke|false|not true|laughable|hardly|lol|my foot|yeah right)\b",
             r"\b(?:not|isn't|wasn't|definitely not|far from)\s+(?:\w+\s+)?low[- ]?tracking\b",
         ]),
    dict(id="clumping_fail", label="Poor clumping, mushy or sticks to box",
         level1="Product performance", polarity="pain", journey="3 First use", categories=["Cat Litter"],
         definition="Clumps fall apart, litter turns to mush/paste, cements to the pan, or urine "
                    "pools instead of being absorbed.",
         include=[
             rf"\b{NEG}\s+{W}{{0,2}}(?:clump|clumps|clumping|absorb|absorbs|absorbing)\b(?!\s+(?:the\s+|any\s+)?(?:smells?|odou?rs?|scents?|stink))",
             r"\b(?:poor|bad|weak|terrible|horrible|awful|lousy|no|soft|loose|mushy|zero|minimal|crumbly) clump(?:s|ing)?\b",
             r"\bclumps? (?:fall|falls|fell|falling|break|breaks|broke|breaking|crumble|crumbles|crumbled|crumbling|disintegrate\w*)(?: apart| up)?\b|\b(?:falls|fell|breaks|broke|crumble\w*) apart\b",
             r"\b(?:mush|mushy|muddy|mud|sludge|slushy|paste|pasty|soupy|soggy|gooey|goo|cement|concrete)\b",
             r"\b(?:sticks?|stuck|sticking|cements?|cemented|glued|cakes?|caked|caking|clings?) (?:to|on) (?:the )?(?:bottom|box|pan|sides?|liner|tray|litter box|scoop|scooper)\b",
             r"\b(?:hard|impossible|difficult|a pain) to (?:scoop|scrape|chisel|remove (?:the )?(?:clumps?|litter)|get (?:the )?(?:clumps?|litter) out|clean (?:the |out the )?(?:box|pan|tray|litter box))\b",
             r"\b(?:urine|pee) (?:pools?|pooled|pooling|soaks? through|sits? on the bottom)\b|\bpools? (?:at|on) the bottom\b",
             r"\b(?:clumping|clumps?) (?:was|is|were|are) (?:not|n't|never) (?:very |that |so )?(?:good|great|strong|hard|tight|firm)\b|\b(?:doesn't|does not|didn't|did not|won't|can't|not) (?:hold|absorb|soak up) (?:the )?(?:urine|pee|liquid|moisture)\b|\b(?:not|doesn't|does not|didn't|did not) work (?:well |very well )?for (?:\w+ )?(?:clumping)\b",
         ],
         mask=[
             r"\b(?:doesn't|does not|didn't|did not|don't|never|won't|not|no|n't)\s+(?:\w+\s+)?(?:stick|sticks|stuck|mush|mushy|mud|muddy|sludge|paste)\b",
             r"\bclumps? (?:like|as hard as) (?:cement|concrete|a rock)\b",
             r"\bno (?:more )?(?:scraping|chiseling)\b",
         ]),
    dict(id="bad_smell", label="Product smells bad / scent too strong",
         level1="Product quality & consistency", polarity="pain", journey="3 First use", categories=None,
         definition="The product itself smells bad or its added scent/perfume is overpowering "
                    "(not about litter-box odor control).",
         include=[
             (r"\b(?:horrible|terrible|awful|bad|strong|overpowering|overwhelming|nasty|disgusting|chemical|perfume|perfumy|perfumed|weird|funky|foul|rancid|toxic|harsh|sickening|pungent|unbearable|offensive|gross|rotten|musty|fishy|sour|vile|putrid)\s+(?:\w+\s+)?(?:smells?|scents?|odou?rs?|fragrances?|stench)\b", ["Dog Food", "Flea & Tick"]),
             (r"\b(?:smell|smells|smelled|scent|scents|odou?r|odou?rs|fragrance)\s+(?:is |was |are |were )?(?:so |very |really |too |extremely |super |way too |pretty |kind of )?(?:horrible|terrible|awful|bad|strong|overpowering|overwhelming|nasty|disgusting|chemical|weird|funky|foul|rancid|harsh|sickening|pungent|unbearable|gross|off|strange|toxic)\b", ["Dog Food", "Flea & Tick"]),
             (r"\b(?:perfume\w*|fragrance\w*|scent(?:ed)?|chemical|febreze|lavender|artificial|floral|fake|gain|glade)\s+(?:\w+\s+){0,2}(?:is |was |are |were )?(?:so |too |very |way too |overly |extremely |really )?(?:strong|overpowering|overwhelming|awful|horrible|terrible|bad|nasty|sickening|gross|weird|harsh|disgusting|unbearable)\b|\b(?:strong|overpowering|overwhelming|awful|horrible|terrible|nasty|sickening|harsh|disgusting|chemical|fake)\s+(?:perfume|fragrance|scent|chemical smell|floral)\b|\b(?:too|overly|heavily|strongly) (?:scented|perfumed)\b|\blitter (?:itself )?(?:smells?|smelled) (?:bad|awful|terrible|horrible|weird|funky|strange|gross|nasty)\b|\b(?:scent|perfume|fragrance|smell of the litter)\s+(?:is|was)\s+(?:the )?(?:worst|horrible|awful|terrible|nauseating|overpowering|sickening|gross|disgusting)\b|\bnot (?:really )?unscented\b|\b(?:supposed to be|says|said|labell?ed|claims? to be)\s+(?:it'?s?\s+)?unscented\b", ["Cat Litter"]),
             r"\b(?:headaches?|migraines?)\b",
             r"\b(?:smells?|smelled|smelling) (?:like|of) (?:chemicals?|gasoline|kerosene|bleach|cleaner|perfume|rotten|garbage|trash|vomit|fish|plastic|mold)\b",
             (r"\b(?:stinks?|stunk|stinky|reeks?|reeked|smelly)\b", ["Dog Food", "Flea & Tick"]),
         ],
         mask=[
             r"\b(?:no|not|isn't|wasn't|without|doesn't|does not|didn't|never|zero|minimal|little|light|mild|faint|subtle|pleasant|nice|great|good|fresh|clean|lovely|wonderful)\s+(?:\w+\s+){0,3}(?:smells?|scents?|odou?rs?|fragrances?)\b",
             r"\b(?:ammonia|urine|pee|piss|poop|feces|box|litter box|cat box|cat)\s+(?:smell|smells|odou?r|odou?rs|stench|scent)\b",
             r"\b(?:bad|strong|nasty|horrible|terrible|awful|foul|unpleasant)\s+(?:litter box |box |cat |urine |pee |poop )?(?:smells?|odou?rs?)\s+(?:from|of|in) (?:the |my |our )?(?:box|litter|litter box|cats?|urine|pee|poop)\b",
             r"\b(?:eliminates?|controls?|kills?|masks?|covers?|removes?|absorbs?|neutrali[sz]es?|gets rid of|no more|helps? with|for)\s+(?:the |any |all |those |that |bad |strong |nasty |horrible )*(?:smells?|odou?rs?|stench)\b",
         ]),
    dict(id="changed_inconsistent", label="Formula changed / inconsistent batches",
         level1="Product quality & consistency", polarity="pain", journey="4 Long-term", categories=None,
         definition="Product no longer the same: new formula/recipe, a bad or different batch, "
                    "or it stopped working the way it used to (incl. fleas becoming resistant).",
         include=[
             r"\b(?:new|changed|change|changes|different|reformulated|reformulation|altered|updated|newer)\s+(?:the )?(?:formula|formulation|recipe|ingredients|kibble|texture|consistency|pellets?|scent|version)\b",
             r"\b(?:formula|formulation|recipe|ingredients|product|kibble|litter|food|collar|it)\s+(?:has |was |have |were |must have |must've )?(?:been )?(?:changed|reformulated|altered|different now)\b",
             r"\b(?:they|manufacturer|company|someone|something|maker|brand)\s+(?:has |have |must have |must've |recently |obviously |apparently )?(?:changed|altered|reformulated)\b",
             r"\bnot (?:the same|what it used to be|like (?:it )?used to|as good as (?:it )?(?:used to|before|it was))\b",
             r"\b(?:no longer|not)\s+(?:works?|working|effective|as effective)\s+(?:like|as)\s+(?:it )?(?:used to|before|it did)\b",
             r"\bused to (?:work|last|love|clump|control|eat|kill|keep)\b|\bused to be (?:great|good|better|the best|my favou?rite|perfect|wonderful|excellent|awesome|amazing|so good|really good|a good)\b",
             r"\b(?:work|works|clump|clumps|last|lasts|kill|kills)\s+(?:anymore|any more)\b|\b(?:stopped|quit)\s+(?:working|clumping|killing)\b",
             r"\b(?:bad|bogus|different|defective|weird|off|strange|faulty|terrible|horrible)\s+(?:batch|batches|lot|shipment)\b",
             r"\b(?:fleas?|ticks?)\s+(?:have |are |have become |became |getting |got |seem )?(?:resistant|immune)\b|\bresistan(?:ce|t)\b|\b(?:built|build|building) (?:up )?(?:a )?(?:tolerance|immunity|resistance)\b|\btolerance\b",
             r"\b(?:quality|product) (?:has )?(?:gone down|declined|dropped|went down|took a nose ?dive|changed|is not the same|isn't the same)\b",
         ],
         mask=[
             r"\bused to (?:it|them|the (?:taste|smell|scent|new))\b|\bget(?:s|ting)? used to\b|\bgot used to\b",
             r"\b(?:change|changed|changing|switch\w*) (?:to|from|over|foods?|brands?|litters?|our|my|his|her)\b",
         ]),
    dict(id="contamination_defect", label="Spoiled, contaminated or defective",
         level1="Product quality & consistency", polarity="pain", journey="3 First use", categories=None,
         definition="Product arrives unusable: moldy, bugs, rancid/stale, foreign objects, expired, "
                    "or (flea & tick) broken collar, empty/leaking tubes.",
         include=[
             (r"\bmou?ld(?:y|ed|ing)?\b", ["Dog Food", "Cat Litter"]),
             (r"\b(?:bugs?|insects?|weevils?|maggots?|larvae|moths?|beetles?|roaches?|ants|pests|mealworms?)\b", ["Dog Food", "Cat Litter"]),
             (r"\b(?:rancid|stale|rotten|rotting|went bad|gone bad|off color|discolou?red|green (?:food|kibble|color))\b|\b(?:was|is|were|seemed|seems|smelled|tasted|been|be|got|gone|already|perhaps|probably|possibly)\s+spoiled\b|\bspoiled\s+(?:food|kibble|meat|product|bag|can|cans|batch)\b", ["Dog Food"]),
             r"\b(?:foreign (?:object|material|matter)|pieces? of (?:plastic|metal|glass|wire|wood|rock|rubber)|(?:plastic|metal|glass|wire) (?:pieces?|shards?|fragments?)|object fell out)\b",
             r"\b(?:expired|out of date|short[- ]dated|close to (?:the )?expir\w*|about to expire|expir(?:es|ation date) (?:in|is|was) (?:a few|next|this|soon|\d+ (?:days|weeks)))\b",
             r"\b(?:old|older) (?:stock|inventory|product|food|batch)\b",
             (r"\b(?:collar|clasp|buckle|clip)s? (?:\w+ )?(?:broke|breaks|broken|snapped|came apart|fell apart|tore|ripped|cracked|defective)\b", ["Flea & Tick"]),
             (r"\b(?:tubes?|vials?|applicators?|pipettes?|ampules?|doses?) (?:were |was |are |is |came )?(?:\w+ )?(?:empty|leaking|leaked|broken|half (?:empty|full)|dried)\b|\b(?:empty|leaking|broken) (?:tubes?|vials?|applicators?|bottles?|sprayer|nozzle|pump)\b", ["Flea & Tick"]),
             (r"\b(?:sprayer|nozzle|pump|trigger) (?:doesn't|does not|didn't|did not|won't|wouldn't|stopped|broke|broken|clogged)\b", ["Flea & Tick"]),
             r"\bdefective\b|\bflimsy\b|\bcheaply made\b|\b(?:rips?|ripped|tears?|tore|broke|breaks)\s+(?:very |so |too )?(?:easily|quickly|right away|immediately)\b",
         ],
         mask=[rf"\b(?:no|keeps?|kept|kill(?:s|ed)?|repels?|repelled|against|protect\w* from|prevent\w*|off)\s+(?:\w+\s+)?(?:bugs?|insects?|pests|ants|mosquito\w*)\b",
               r"\b(?:got|get|caught|had|has|have|a)\s+(?:stomach |tummy )?bug\b"]),
    dict(id="price_value", label="Too expensive / price went up",
         level1="Value & listing", polarity="pain", journey="1 Before purchase", categories=None,
         definition="Price is too high, has increased, or the product is not worth the money; "
                    "cheaper elsewhere.",
         include=[
             r"\b(?:expensive|pricey|pricy|overpriced|over[- ]priced|costly)\b",
             r"\b(?:price|prices|cost|costs) (?:has |have |just |recently )?(?:gone up|went up|go up|goes up|increased|increase|keeps? (?:going up|increasing|rising)|doubled|tripled|jumped|skyrocketed|rose|rising|risen|hiked|raised|higher|is ridiculous|is outrageous|is crazy)\b",
             r"\bprice (?:increase|increases|hike|hikes|gouging|jump)\b|\b(?:raised|increased|hiked|doubled|jacked up|jacked) (?:the |their |its )?(?:price|prices)\b",
             r"\bnot worth (?:the (?:money|price|cost|cash)|\$|paying|what (?:i|we|you) paid|that (?:much|price))\b|\b(?:rip[- ]?off|ripoff|gouging|highway robbery)\b",
             r"\b(?:cheaper|less|lower price|better price|half the price) (?:at|in|from|on) (?:the )?(?:store|stores|pet ?store|petco|petsmart|walmart|chewy|costco|target|tractor supply|vet|local|grocery)\b",
             r"\b(?:can't|cannot|couldn't) afford\b|\bfinancial burden\b|\bmoney is tight\b",
         ],
         mask=[
             r"\b(?:good|great|best|excellent|fair|reasonable|decent|unbeatable|amazing|fantastic|nice|low|lower|cheaper|affordable|competitive)\s+(?:price|prices|pricing|value|deal|cost)\b",
             r"\b(?:well )?worth (?:the|every) (?:price|money|penny|cent|cost)\b",
             r"\bnot (?:too |that |very |so |overly |super |really |terribly |crazy |outrageously |ridiculously |as )?(?:expensive|pricey|costly)\b|\bless expensive\b|\binexpensive\b",
             r"\b(?:more|much more|way more|twice as|even more)\s+expensive\s+(?:there|at|in|from|than (?:the |at |in )?(?:vet|store|stores|petco|petsmart|walmart|chewy|office|clinic))\b",
             r"\b(?:the |other |those |name[- ]brand |pricier |more )?expensive\s+(?:products?|brands?|ones|stuff|name brands?|versions?|options?|alternatives?|stuff from)\b",
         ]),
    dict(id="listing_mismatch", label="Not as described / wrong item / false claims",
         level1="Value & listing", polarity="pain", journey="1 Before purchase", categories=None,
         definition="Product differs from the listing or package claims: wrong item/size/flavor, "
                    "misleading picture, false advertising.",
         include=[
             r"\b(?:not|isn't|wasn't|nothing)\s+(?:as|like)\s+(?:described|advertised|pictured|shown|stated|listed|promised|the (?:picture|photo|description|image|ad|listing))\b",
             r"\bfalse(?:ly)? (?:advertis\w*|claims?|labell?ing|description)\b|\bmislead\w*|\bmisrepresent\w*|\bdeceptive\b|\bbait and switch\b",
             r"\bwrong\s+(?:item|product|size|flavou?r|formula|bag|kind|type|scent|colou?r|version|one|stuff|thing|recipe|variety|order|count|quantity)\b",
             r"\b(?:received|got|sent|shipped|came|delivered)\s+(?:me\s+)?(?:a\s+|an\s+|the\s+)?(?:completely\s+|totally\s+)?different\s+(?:item|product|size|flavou?r|formula|bag|kind|type|scent|colou?r|version|recipe|variety)\b",
             r"\b(?:received|got|sent|came|shipped)\s+(?:me\s+)?(?:the\s+)?(?:wrong|different|an? (?:different|older|old))\b",
             r"\b(?:smaller|less|different|lighter)\s+than\s+(?:the\s+)?(?:pictured|described|advertised|shown|expected|stated|listed|picture|photo|description|image|ad)\b",
             r"\bdoesn't match (?:the )?(?:picture|description|photo|listing|title)\b",
             r"\b(?:incorrect|wrong|misleading) (?:image|picture|photo|description|listing|title|label)\b|\b(?:picture|image|photo|description)\s+(?:shows?|showed|says?|said)\s+(?:\w+\s+){0,5}(?:but|and)\s+(?:we |i )?(?:only )?(?:received|got)\b",
         ],
         mask=[r"\b(?:exactly |just )?as (?:described|advertised|pictured|shown|expected)\b",
               r"\b(?:thought|think|assumed|wondered if)\s+(?:\w+\s+){0,4}(?:wrong|different)\s+\w+"]),
    dict(id="damaged_packaging", label="Arrived damaged, opened or leaking",
         level1="Delivery & service", polarity="pain", journey="2 Delivery", categories=None,
         definition="Shipment arrives damaged: torn bags, dented/opened cans, spilled litter, "
                    "poor packing, signs of tampering.",
         include=[
             r"\b(?:arrived|came|delivered|received|showed up|got here)\s+(?:\w+\s+){0,3}(?:damaged|broken|busted|crushed|smashed|dented|torn|ripped|punctured|opened|open|leaking|leaked|split|burst|wet|soaked)\b",
             rf"\b(?:damaged|broken|busted|crushed|smashed|dented|torn|ripped|punctured|leaking|leaked|split|burst|bulging)\s+(?:\w+\s+)?{CONTAINER}\b",
             rf"\b{CONTAINER}\s+(?:was|were|is|are|had been|came|arrived)\s+(?:\w+\s+)?(?:damaged|broken|busted|crushed|smashed|dented|torn|ripped|punctured|leaking|leaked|split|burst|bulging)\b",
             rf"\b{CONTAINER}\s+(?:was|were)\s+(?:already|completely|wide|partially|half)\s+open(?:ed)?\b",
             r"\b(?:spilled|spilling|spill|spills|poured out|leaked out|leaking out|went everywhere)\b",
             r"\b(?:poorly|badly|improperly|terribly|horribly|not|sloppily)\s+(?:packed|packaged|wrapped|boxed|sealed|taped)\b|\bno (?:box|packaging|padding|protection)\b",
             r"\b(?:tampered|resealed|already opened|previously opened|used and returned|been opened)\b",
             r"\bdents?\b|\bdented\b",
             r"\bholes? (?:in|poked in|on) (?:the |one of the )?(?:bag|bags|box|can|cans|package|container)\b",
         ],
         mask=[
             r"\b(?:no|not|wasn't|weren't|never|without)(?: any)?\s+(?:damage|damaged|dents?|dented|broken|leaks?|leaking|spills?)\b",
             r"\b(?:well|nicely|securely|properly|carefully|perfectly)\s+(?:packed|packaged|wrapped|boxed)\b",
         ]),
    dict(id="delivery_problem", label="Late, missing or short delivery",
         level1="Delivery & service", polarity="pain", journey="2 Delivery", categories=None,
         definition="Order arrives late, never arrives, arrives short (fewer bags/cans than paid "
                    "for), or the driver mishandles it.",
         include=[
             r"\b(?:never|didn't|did not|haven't|have not|still haven't|has not|hasn't)\s+(?:\w+\s+)?(?:arrive|arrived|received|receive|delivered|showed up|show up)\b",
             r"\b(?:order|package|item|product|box|bags?|shipment|it)\s+(?:\w+\s+)?(?:never|didn't|did not|hasn't|has not|still hasn't)\s+(?:come|came)\b",
             r"\b(?:late|delayed|slow|lost)\s+(?:delivery|deliveries|shipping|shipment|package|order)\b|\b(?:delivery|shipping|shipment|package|order)\s+(?:was |is |were )?(?:late|delayed|lost|slow|missing)\b",
             r"\b(?:arrived|came|come|delivered)\s+(?:\w+\s+){0,3}(?:late|days late|a week late|weeks late)\b|\b\d+ days late\b",
             r"\b(?:only|just)\s+(?:received|got|came with|sent|delivered|getting|get)\s+(?:one|1|two|2|three|3|four|4|half|part|a single|\d+)\s+(?:of|out of|bag|bags|box|boxes|can|cans|case|cases|pack|packs|item|items|pouch|pouches|tube|tubes|collar|collars|dose|doses|bottle|bottles|jug|jugs|pail|pails)\b",
             rf"\b(?:missing|short)\s+(?:\w+\s+)?(?:bags?|boxes|cans?|items?|packs?|doses?|tubes?|collars?|units?|bottles?|cases?)\b",
             r"\b(?:driver|delivery (?:person|guy|man|driver)|ups|fedex|usps|carrier|courier)\b\s+(?:\w+\s+){0,3}(?:left|threw|dropped|tossed|thrown|refused|didn't|did not)\b",
         ],
         mask=[]),
    dict(id="authenticity", label="Counterfeit / untrusted seller",
         level1="Delivery & service", polarity="pain", journey="2 Delivery", categories=None,
         definition="Suspects the item is fake, counterfeit or from an untrusted third-party "
                    "seller; advises buying from the vet or a store instead.",
         include=[
             r"\b(?:counterfeit|counter[- ]fit|fake|fakes|knock[- ]?offs?|bootleg|imitation|not genuine|not authentic)\b",
             r"\bnot (?:the )?real (?:thing|deal|product|one|stuff|seresto|frontline|advantage)\b",
             r"\b(?:third|3rd)[- ]party (?:seller|sellers|vendor|vendors)\b|\b(?:from|by) (?:this|that|the|a|another) (?:seller|vendor|merchant)\b",
             r"\b(?:buy|get|purchase|order)\s+(?:it |them |these |this |yours )?(?:from|at|through)\s+(?:your|the|a|my)\s+(?:vet|veterinarian|pet store|local (?:pet )?store)\b",
         ],
         mask=[r"\bfake (?:fur|leather|grass|plants?)\b"]),
    dict(id="hard_to_use", label="Hard to apply, messy, or won't stay on",
         level1="Usability", polarity="pain", journey="3 First use", categories=None,
         definition="Product is awkward to use: hard to apply or give, greasy residue, collar "
                    "won't stay on or gets chewed off, bag can't be resealed, too heavy.",
         include=[
             r"\b(?:hard|difficult|impossible|tricky|a pain|a struggle|a nightmare)\s+to\s+(?:apply|use|open|put on|get on|administer|give|pour|lift|carry|reseal|close|squeeze|fit|adjust|pill|swallow)\b",
             (r"\b(?:greasy|oily)\b", ["Flea & Tick"]),
             r"\b(?:won't|wont|doesn't|does not|didn't|did not|wouldn't|would not)\s+stay on\b|\b(?:collar|it|tag|band|they|them|one|product)\s+(?:\w+\s+)?(?:falls|fell|falling|keeps? falling|kept falling|keeps? coming|came|slips?|slipped|slid)\s+off\b",
             (r"\b(?:chewed|ate|eaten|chewing)\s+(?:it |the collar |his collar |her collar |the other dog's collar )?(?:off|up|through)\b", ["Flea & Tick"]),
             (r"\b(?:collar|it|band|strap)\s+(?:is |was |runs |felt |seems )?(?:way )?(?:too|very|so|really)\s+(?:tight|loose|short|long|stiff|bulky|big|small|wide|thick)\b|\b(?:too|very|so|way too)\s+(?:tight|loose|short|stiff|bulky|big|small|wide|thick)\s+(?:for|on|around)\s+(?:his|her|their|my|the|a)\s+(?:neck|dog|cat|pup|puppy|kitten)\b", ["Flea & Tick"]),
             r"\b(?:no|not)\s+(?:re-?sealable|zip(?:per|lock|loc)?|resealable)\b|\b(?:zip(?:per|lock|loc)?|seal|resealable)\s+(?:\w+\s+)?(?:doesn't|does not|didn't|won't|broke|broken|failed|fails|separates|came off)\b",
             r"\b(?:too|so|very|terribly|really|extremely|insanely)\s+heavy\b|\b(?:can't|cannot|couldn't|unable to|hard to|difficult to)\s+(?:lift|carry|move|drag|pour)\s+(?:it|them|the (?:bag|box|pail|jug|container|case|tub))\b",
             (r"\b(?:spit|spits|spat)\s+(?:the |it |out )?(?:pills?|tablets?)\b|\bhard to (?:give|pill)\b", ["Flea & Tick"]),
         ],
         mask=[r"\beasy to (?:apply|use|open|give)\b",
               r"\b(?:not|isn't|wasn't|never|n't)\s+(?:too|very|so|that|overly)?\s*heavy\b",
               r"\b(?:not|isn't|wasn't|never)\s+(?:too |that |very |so |at all )?(?:difficult|hard)\s+to\b"]),
    dict(id="returns_service", label="Can't return / refund / poor service",
         level1="Delivery & service", polarity="pain", journey="2 Delivery", categories=None,
         definition="Problems after purchase: item not returnable, refund refused, unhelpful "
                    "customer service.",
         include=[
             r"\b(?:can't|cannot|couldn't|could not|unable to|won't let me|wouldn't let me|not able to|no way to|didn't allow|doesn't allow|won't allow|not allowed to)\s+(?:\w+\s+){0,2}(?:return|refund|exchange|send (?:it |them )?back|get (?:a |my )?(?:money|refund))\b",
             r"\b(?:non[- ]?returnable|not returnable|unreturnable|no returns?|no refunds?|non[- ]?refundable|return policy|not eligible for (?:a )?return)\b",
             r"\b(?:customer (?:service|support|care)|seller (?:never|didn't|did not|won't) (?:respond|reply|answer))\b",
             r"\b(?:want|wanted|need|requested|asked for|would like|demand|deserve)\s+(?:a |my |our )?(?:refund|money back|replacement)\b",
         ],
         mask=[
             r"\b(?:easy|hassle[- ]free|no problem|quick|painless)\s+(?:returns?|refunds?|exchange)\b|\b(?:returns?|refunds?)\s+(?:was|were|is|are)\s+(?:easy|quick|no problem|painless)\b",
             r"\bcustomer (?:service|support|care)\s+(?:was|is|were|has been)\s+(?:great|excellent|amazing|wonderful|helpful|awesome|fantastic|good|quick|responsive|very helpful)\b",
         ]),
    dict(id="safety_concern", label="Safety scare: recall, FDA/EPA, toxic",
         level1="Trust & safety", polarity="pain", journey="4 Long-term", categories=None,
         definition="Worry triggered by news or research: recalls, FDA/EPA reports, lawsuits, "
                    "reported pet deaths, heart disease (DCM), cancer warnings, toxic ingredients.",
         include=[
             r"\b(?:recalled|recalls)\b|\b(?:a|the|product|voluntary|fda|massive|recent|big|huge|another|any|food|been a|was a|under|on)\s+recall\b|\brecall\s+(?:on|of|list|notice|news|for)\b", r"\b(?:fda|epa|class action|lawsuit|lawsuits|sued|congress|investigation|investigating|warning letter)\b",
             r"\b(?:in|on) the news\b|\bnews (?:reports?|articles?|stor(?:y|ies))\b|\b(?:reports?|reported) (?:of )?(?:deaths?|dying|illness\w*|incidents?)\b",
             r"\b(?:thousands|hundreds) of (?:pets|dogs|cats|deaths|reports|incidents)\b",
             r"\b(?:dcm|cardiomyopathy|heart disease|taurine)\b|\b(?:cancer (?:warning|risk|causing|linked)|causes? cancer|carcinogen\w*|prop(?:osition)? ?65)\b",
             r"\btoxic\b|\b(?:dangerous|unsafe|not safe|deadly|lethal)\b",
         ],
         mask=[r"\bnon[- ]?toxic\b|\bnot toxic\b", r"\bsafe and (?:effective|non)\b"]),

    dict(id="wears_off", label="Wears off too soon / doesn't last",
         level1="Product performance", polarity="pain", journey="4 Long-term", categories=["Flea & Tick", "Cat Litter"],
         definition="Works at first but protection (or the litter) lasts much less than promised: "
                    "'only lasted 2 weeks', 'worked for a day', 'wore off'.",
         include=[
             r"\bonly (?:works?|worked|lasts?|lasted|lasting|good|effective|kept them away|protected)\s+(?:for\s+)?(?:about |maybe |like )?(?:a|one|two|three|four|five|six|\d+|a few|a couple(?: of)?)\s+(?:day|days|week|weeks|month|months|hours?)\b",
             r"\b(?:worked|works|working|was great|was good|helped|effective)\s+(?:great |well |fine |ok |okay |good )?(?:for|at)\s+(?:first|a (?:day|week|few days|few weeks|couple)|the first (?:few )?(?:days?|weeks?|month))\b",
             r"\b(?:stopped|quit|ceased) working (?:after|within)\b|\b(?:wore|wears|wearing|wear) off\b",
             r"\b(?:doesn't|does not|didn't|did not|won't|will not|not)\s+last\s+(?:\w+\s+){0,2}(?:long|a month|the full|the whole|8 months|eight months|3 months|three months|as long|for (?:the|a))\b",
             r"\blast(?:s|ed)? (?:only|just|barely) (?:about |maybe )?(?:a|one|two|three|\d+|a few|a couple(?: of)?) (?:day|days|week|weeks)\b",
             r"\b(?:supposed to|claims? to|says? (?:it )?(?:will )?)\s*(?:last|protect|work)\s+(?:\w+\s+){0,3}(?:months?|weeks?)\b",
         ],
         mask=[r"\blasts? (?:a long time|longer|forever|all month|the full|for months)\b"]),
    dict(id="texture_size", label="Texture or kibble size problems",
         level1="Product quality & consistency", polarity="pain", journey="3 First use", categories=["Dog Food"],
         definition="Physical form of the food is wrong: kibble too big/small/hard, crumbs and powder "
                    "in the bag, watery or mushy wet food, missing gravy or chunks.",
         include=[
             r"\b(?:pieces|kibble|kibbles|bits|chunks|nuggets|morsels|pellets)\s+(?:are|were|is|was)?\s*(?:way |too |very |so |really |extremely )?(?:big|large|huge|small|tiny|hard|dry|crumbly|bigger|smaller|harder)\b",
             r"\b(?:too|very|so|way too|extremely)\s+(?:big|large|small|tiny|hard|dry)\s+(?:for|pieces|kibble|bits|chunks)\b",
             r"\bcrumbs?\b|\bcrumbled\b|\bcrumbly\b|\bbroken (?:pieces|kibble)\b|\bhard as (?:rocks?|a rock|stones?)\b",
             r"\b(?:no|not enough|lack of|missing the|less|barely any|hardly any)\s+(?:gravy|sauce|chunks|shreds|shredded|pieces of meat)\b",
             r"\b(?:food|cans?|pate|it|texture|consistency|stew|meal)\s+(?:is|was|are|were|looks?|looked|seems?|seemed|came out)?\s*(?:very |so |too |really |more |extremely )?(?:watery|mushy|soupy|runny|slimy)\b(?!\s+(?:and\s+\w+\s+)?(?:stools?|poops?|poo|bowel|diarr?h\w*|vomit\w*))|\b(?:very|so|too|more|really|extremely) watery\b(?!\s+(?:stools?|poops?|poo|diarr?h\w*|vomit\w*))",
             r"\b(?:consistency|texture)\s+(?:is|was|has|had)\s+(?:\w+\s+)?(?:off|wrong|different|weird|changed|bad|terrible|like)\b",
         ],
         mask=[r"\b(?:perfect|right|good|great|nice|ideal)\s+(?:size|texture|consistency)\b", r"\b(?:not too|isn't too|wasn't too)\s+(?:big|small|hard)\b"]),

    # ================================ PRAISE POINTS ===============================
    dict(id="pet_loves", label="Pet loves it / eats eagerly",
         level1="Pet health & acceptance", polarity="praise", journey="3 First use", categories=None,
         definition="The pet clearly enjoys the product: loves the taste, eats it all, cleans "
                    "the bowl; (litter) cat uses it right away.",
         include=[
             r"\b(?:loves|adores|enjoys|devours|gobbles|inhales|scarfs|wolfs|likes)\b",
             rf"\b(?:dogs?|cats?|pups?|pupp(?:y|ies)|kitt(?:y|ies|en|ens)|fur ?bab(?:y|ies)|babies|boys?|girls?|they|both|he|she)\s+{W}{{0,2}}(?:love|loved|adore|adored|enjoy|enjoyed|like|liked|devour|devoured|gobble|gobbled|inhale|inhaled|scarf|scarfed)\b",
             r"\b(?:can't|cannot|can not)\s+get enough\b|\b(?:go|goes|went|going)\s+(?:crazy|nuts|wild|bananas)\s+(?:for|over|when)\b",
             r"\blicks? (?:the |his |her |their )?(?:bowl|plate|dish) clean\b|\bclean(?:s|ed)? (?:the |his |her |their )?(?:bowl|plate|dish)\b",
             r"\b(?:eats?|ate|eating|finishes|finished|gobbled)\s+(?:it all|every bite|every bit|all of it|the whole|it right up|right up|it up|everything)\b",
             r"\b(?:favou?rite|fave)\b",
             (r"\b(?:took to it|took right to it|uses? it (?:right away|immediately|with no|without)|transitioned (?:easily|well|seamlessly|without)|no (?:accidents|issues using))\b", ["Cat Litter"]),
         ],
         mask=[rf"\b{NEG}\s+(?:\w+\s+)?(?:like|likes|love|loves|enjoy|enjoys|eat it)\b"]),
    dict(id="health_benefits", label="Healthier coat, skin, weight or energy",
         level1="Pet health & acceptance", polarity="praise", journey="4 Long-term", categories=["Dog Food"],
         definition="Visible health improvements credited to the food: shiny coat, less itching or "
                    "shedding, healthy weight, more energy.",
         include=[
             r"\b(?:shiny|shinier|soft|softer|silky|healthy|healthier|beautiful|glossy|lustrous|thick|thicker|gorgeous)\s+(?:coats?|fur|hair|skin)\b",
             r"\b(?:coat|coats|fur|skin)\s+(?:is|are|has|have|looks?|looking|became|got|feels?)\s+(?:so |very |much |really |never )?(?:shiny|shinier|soft|softer|healthy|healthier|beautiful|glossy|better|great|amazing|silky|gorgeous)\b",
             r"\b(?:less|reduced|no more|stopped|without)\s+(?:shedding|itching|scratching|hot spots|dandruff|flaky skin|tear stains)\b",
             r"\b(?:more|lots of|full of|great|good|higher|high|tons of)\s+energy\b|\benergetic\b",
             r"\b(?:healthy|ideal|good|perfect|right)\s+weight\b|\bmaintains?\s+(?:a |her |his |their )?(?:healthy |good )?weight\b|\b(?:lost|losing|lose)\s+(?:the |some |a few )?(?:extra )?(?:weight|pounds|lbs)\b",
             r"\b(?:allerg\w+|itch\w*|skin (?:issues|problems)|scratching)\s+(?:\w+\s+){0,3}(?:gone|cleared|disappeared|better|improved|went away|stopped|subsided)\b",
         ],
         mask=[r"\b(?:the |nutro |blue buffalo |hill's |science diet )?(?:healthy|perfect|ideal) weight (?:formula|recipe|food|version|kibble|dry|adult|blend|line|bag|variety|nutro|small|large|chicken|lamb)\b|\b(?:nutro|blue buffalo|science diet|hill's|life protection|wellness|purina one|pro plan) (?:\w+ ){0,2}(?:healthy|perfect|ideal) weight\b",
               r"\b(?:if|whether|don't know if|not sure if|unsure if|hope\w*|hoping|trying to|try to|want (?:her|him|them) to|need(?:s)? to)\s+(?:\w+\s+){0,3}(?:lose|lost|losing)\s+(?:any\s+)?weight\b"]),
    dict(id="good_digestion", label="Good digestion / firm stool",
         level1="Pet health & acceptance", polarity="praise", journey="4 Long-term", categories=["Dog Food"],
         definition="Food agrees with the pet: firm/normal stool, no more vomiting or diarrhea, "
                    "gentle on a sensitive stomach.",
         include=[
             r"\b(?:firm|firmer|solid|normal|good|healthy|better|smaller|consistent|perfect|regular|nice|great)\s+(?:stools?|poops?|poo|bowel movements?|bms|bowels|digestion)\b",
             rf"\b(?:no|no more|stopped|without|fewer|less)\s+{W}?(?:vomit\w*|diarr?h\w*|throwing up|upset stomach|stomach (?:issues?|problems?|upset)|tummy (?:issues?|troubles?|problems?)|loose stools?|gas|runny)\b",
             r"\b(?:easy|easier|gentle|good)\s+on\s+(?:his |her |their |the |my dog's |my dogs' |our )?(?:stomach|stomachs|tummy|tummies|digestion|system|gut)\b",
             r"\b(?:stomach|tummy|digestive|gi)\s+(?:issues?|problems?|troubles?)\s+(?:\w+\s+){0,2}(?:gone|resolved|cleared|better|improved|went away|stopped|solved|fixed|disappeared)\b",
             r"\b(?:helps?|helped|great for|works for|good for|perfect for|ideal for)\s+(?:\w+\s+){0,3}(?:sensitive|upset|delicate)\s+(?:stomach|stomachs|tummy|tummies)\b",
             r"\bdigest(?:s|ed|ing)?\s+(?:it\s+)?(?:well|easily|great|fine|better)\b",
         ],
         mask=[r"\bto be (?:extra |more |a little )?gentle on\b"]),
    dict(id="effective", label="Works: kills / prevents fleas & ticks",
         level1="Product performance", polarity="praise", journey="3 First use", categories=["Flea & Tick"],
         definition="Treatment visibly works: fleas/ticks die or disappear, no more scratching, "
                    "protection lasts.",
         include=[
             r"\b(?:works?|worked|working)\s+(?:so |really |very |pretty )?(?:great|well|good|perfectly|wonders|like a charm|as (?:advertised|described|expected|promised|intended|it should)|fast|quickly|immediately|instantly|amazing|amazingly|wonderful|beautifully|effectively|excellent)\b",
             r"(?:^|[.!?] )(?:it |this |they )?(?:works|worked)(?:[.!? ]|$)",
             rf"\b(?:kills?|killed|killing|gets? rid of|got rid of|eliminat\w*|wiped out|knocks? out|knocked out)\s+{W}{{0,3}}{PESTS}\b",
             rf"\b(?:no|zero|not a single|not one|haven't (?:seen|found|had)|never (?:see|saw|seen|found)|didn't (?:see|find)|free of|no more|no sign of|not seen any|no signs of)\s+{W}{{0,2}}{PESTS}\b",
             rf"\b(?:flea|tick)[- ]free\b|\bdead {PESTS}\b|\b{PESTS} (?:are |were )?(?:gone|dead|dying|dropped|fell off|disappeared)\b",
             r"\b(?:does|did) (?:the|its) (?:job|trick)\b|\bdoes what it (?:says|claims|should|is supposed to)\b",
             r"\b(?:very |highly |so |super |really )?effective\b",
             r"\b(?:no more|stopped|less|without the|no)\s+(?:scratching|itching|biting)\b",
         ],
         mask=[
             r"\b(?:not|isn't|wasn't|never|barely|hardly|in|less|not very|not as)\s*effective\b",
             rf"\b{NEG}\s+{W}{{0,2}}(?:kill|kills|killed|get rid of|eliminate|work|works|worked)\b",
         ]),
    dict(id="odor_control_good", label="Great odor control",
         level1="Product performance", polarity="praise", journey="3 First use", categories=["Cat Litter"],
         definition="Litter keeps the box and home free of urine/feces smell.",
         include=[
             rf"\b(?:no|zero|without|little|minimal|hardly any|barely any|never any|no more)\s+{W}?{ODOR}\b",
             rf"\b(?:controls?|controlled|controlling|eliminates?|eliminated|kills?|killed|masks?|masked|traps?|trapped|locks?|locked|absorbs?|absorbed|neutrali[sz]es?|neutrali[sz]ed|holds?|keeps?|covers?|hides?|seals?|sealed|takes? care of|gets? rid of)\s+{W}{{0,2}}{ODOR}\b",
             r"\b(?:odou?r|smell) control (?:is |was )?(?:great|amazing|excellent|good|fantastic|superb|awesome|incredible|outstanding|unbeatable|perfect|the best|top notch)\b|\b(?:great|amazing|excellent|good|fantastic|superb|awesome|incredible|outstanding|unbeatable|perfect|best|superior)\s+(?:odou?r|smell) control\b",
             r"\b(?:can't|cannot|can not|couldn't|don't|do not|never)\s+(?:even\s+)?smell\b|\b(?:doesn't|does not|don't|didn't|never)\s+(?:smell|stink)\b",
             r"\b(?:house|home|room|apartment|place)\s+(?:\w+\s+){0,2}smells?\s+(?:fresh|clean|good|great|nice|amazing)\b",
         ],
         mask=[
             rf"\b{NEG}\s+(?:really |even |completely |fully )?(?:control|eliminate|kill|mask|trap|lock|absorb|neutrali[sz]e|hold|keep|cover|hide|seal|help|take care of|get rid of)\w*\s+{W}{{0,2}}{ODOR}\b",
             r"\b(?:no|zero|poor|little|minimal|bad|terrible|horrible|awful|lousy|weak)\s+(?:odou?r|smell)\s+control\b",
             r"\bwish\w*\s+(?:\w+\s+){0,5}(?:mask|control|cover|eliminate|absorb|hide|neutrali[sz]e|trap|lock)\w*\b",
         ]),
    dict(id="low_dust_tracking", label="Low dust & low tracking",
         level1="Product performance", polarity="praise", journey="3 First use", categories=["Cat Litter"],
         definition="Litter produces little dust and stays in the box.",
         include=[
             r"\b(?:no|low|little|less|zero|minimal|hardly any|barely any|not much|virtually no|almost no|reduced|very little|without any)\s+(?:\w+\s+)?(?:dust|tracking|mess)\b",
             r"\bdust[- ]?(?:free|less)\b|\blow[- ]?(?:dust|track\w*)\b",
             r"\b(?:not|isn't|wasn't|never)\s+(?:very |too |that )?dusty\b",
             r"\b(?:doesn't|does not|don't|didn't|won't|never|not)\s+(?:\w+\s+)?(?:track|tracks|stick to (?:their|his|her|the) (?:paws|feet))\b",
         ],
         mask=[
             r"\b(?:dust[- ]?free|low[- ]?dust|low[- ]?tracking|no[- ]?dust|less dust)\b[^.!?]{0,50}\b(?:lie|lies|joke|false|not true|laughable|hardly|lol|my foot|yeah right)\b",
             r"\b(?:not|isn't|wasn't|is not|was not|definitely not|far from|anything but|hardly|claims? to be|supposed to be|says?|said|advertised as|no longer)\s+(?:\w+\s+)?(?:dust[- ]?free|low[- ]?dust|low[- ]?tracking)\b",
             r"\bno longer\s+(?:\w+\s+)?dust\b",
             r"\b(?:says?|said|claims?|claimed|supposed to|advertised|promised|label\w*)\s+(?:\w+\s+){0,3}(?:doesn't|does not|won't|no|low|less|not)\s+(?:\w+\s+)?(?:track\w*|dust\w*)\b",
             r"\b(?:says?|said|claims?|claimed|calls?|called|labell?ed|advertised|marketed)\s+(?:\w+\s+){0,3}(?:dust[- ]?free|low[- ]?dust|low[- ]?tracking|no dust|99(?:\.9)?% dust)\b",
         ]),
    dict(id="clumps_well", label="Clumps well / easy to scoop",
         level1="Product performance", polarity="praise", journey="3 First use", categories=["Cat Litter"],
         definition="Forms firm clumps, absorbs well, and is easy to scoop and clean.",
         include=[
             r"\b(?:clumps?|clumping|clumped)\s+(?:\w+\s+)?(?:well|great|nicely|perfectly|hard|tight|tightly|solid|firmly|instantly|fast|quickly|immediately|beautifully|amazingly|together|like a rock|like cement|like a dream)\b",
             r"\b(?:hard|tight|solid|firm|great|good|excellent|nice|perfect|strong|amazing|awesome|fantastic|best|superior)\s+clump(?:s|ing)?\b",
             r"\beasy\s+(?:to\s+)?(?:scoop|clean|clean up|cleanup|sift|maintain|dispose)\b|\beasy clean[- ]?up\b|\bscoops?\s+(?:easily|clean|cleanly|out easily|nicely)\b",
             r"\b(?:very|super|highly|really|extremely)\s+absorbent\b|\babsorbs?\s+(?:\w+\s+)?(?:well|great|quickly|immediately|instantly|fast)\b",
         ],
         mask=[
             r"\b(?:doesn't|does not|didn't|did not|don't|do not|won't|not|never|barely|hardly|no longer)\s+(?:\w+\s+){0,2}(?:clump|clumps|clumping|absorb|absorbs)\b",
             r"\bnot (?:easy|easily)\b",
             r"\b(?:in no way|no way|not|isn't|wasn't|never)\s+(?:[\w'-]+\s+){0,3}easy to (?:scoop|clean)\b",
         ]),
    dict(id="good_value", label="Good value / lasts long",
         level1="Value & listing", polarity="praise", journey="1 Before purchase", categories=None,
         definition="Price is fair for what you get, cheaper than alternatives, or the product "
                    "lasts a long time.",
         include=[
             r"\b(?:good|great|best|excellent|fair|reasonable|decent|unbeatable|amazing|fantastic|nice|low|competitive|affordable)\s+(?:price|prices|pricing|value|deal|cost)\b",
             r"\b(?:well\s+)?worth\s+(?:the|every|its)\s+(?:price|money|penny|cent|cost|investment)\b|\bworth (?:it|buying)\b",
             r"\b(?:affordable|economical|budget[- ]friendly|cost[- ]effective|inexpensive|reasonably priced)\b",
             r"\b(?:cheaper|less expensive|lower price)\s+(?:than|at|on|here)\b|\bsaves? (?:me |us )?(?:money|a lot|\$)\b|\bsaving money\b|\bbang for (?:your|the|my) buck\b",
             r"\blasts?\s+(?:a long time|longer|forever|for (?:months|weeks|ages)|a while|\d+ (?:weeks|months))\b|\b(?:goes|went) a long way\b",
         ],
         mask=[r"\bnot\s+(?:worth|cheap|affordable|a good (?:deal|value|price))\b|\b(?:isn't|wasn't|not)\s+(?:a\s+)?(?:good|great|fair|reasonable)\s+(?:price|value|deal)\b"]),
    dict(id="convenient_delivery", label="Convenient delivery / Subscribe & Save",
         level1="Delivery & service", polarity="praise", journey="2 Delivery", categories=None,
         definition="Fast, reliable delivery to the door, auto-ship or Subscribe & Save "
                    "convenience (no hauling heavy bags).",
         include=[
             r"\bsubscribe (?:and|&|n) save\b|\bauto[- ]?ship\b",
             r"\b(?:fast|quick|prompt|speedy|on[- ]time|timely|free|easy|convenient|reliable)\s+(?:delivery|shipping|shipment)\b",
             r"\b(?:arrived|came|delivered|shipped|got here)\s+(?:\w+\s+)?(?:quickly|fast|on time|early|promptly|quick|right away|ahead of schedule|in (?:one|two|1|2) days?|next day|the next day)\b",
             r"\b(?:delivered|delivery)\s+(?:right\s+)?(?:to|at)\s+(?:my|our|the)\s+(?:door|doorstep|porch|house|home)\b",
             r"\b(?:don't|do not|no longer|never)\s+have to\s+(?:lug|carry|haul|drive|go to the store|lift|run to)\b|\bconvenien\w*\b(?=[^.!?]{0,60}\b(?:deliver\w*|ship\w*|door|doorstep|subscri\w*|order\w*|amazon|auto[- ]?ship|home|house|prime)\b)|\b(?:deliver\w*|ship\w*|door|doorstep|subscri\w*|order\w*|amazon|auto[- ]?ship|prime)\b[^.!?]{0,60}\bconvenien\w*\b",
         ],
         mask=[r"\b(?:not|wasn't|isn't|never|didn't|did not|weren't|wasnt)\s+(?:\w+\s+)?(?:fast|quick|on time|convenient|arrive on time|delivered on time)\b",
               r"\bcancel\w*\s+(?:\w+\s+){0,2}(?:subscription|subscribe (?:and|&|n) save|s&s|auto[- ]?ship)\b",
               r"\b(?:free )?(?:shipping|delivery)\s+(?:on|at|from|with)\s+(?:chewy|petco|petsmart|walmart|target|costco)\b"]),
    dict(id="recommend_rebuy", label="Will buy again / recommend / vet-recommended",
         level1="Loyalty & trust", polarity="praise", journey="4 Long-term", categories=None,
         definition="Intends to repurchase or recommends the product, or says a vet recommended it.",
         include=[
             r"\b(?:vets?|veterinarians?)\s+(?:\w+\s+){0,2}(?:recommends?|recommended|suggests?|suggested|prescribed|approved)\b|\brecommended by (?:my|our|the)\s+(?:vets?|veterinarian)\b|\bvet[- ]recommended\b",
             r"\b(?:will|would|i'll|we'll|definitely|gonna|going to)\s+(?:definitely\s+|absolutely\s+|surely\s+)?(?:buy|order|purchase|reorder|re-order|use|get)\s+(?:it\s+|this\s+|them\s+|these\s+)?again\b",
             r"\b(?:will|would|i'd|i'll|highly|definitely|strongly)\s+(?:definitely\s+|highly\s+)?recommend\b|\bhighly recommend\w*\b",
             r"\breorder(?:ed|ing)?\b|\bre-order(?:ed|ing)?\b|\b(?:repeat|loyal)\s+(?:customer|buyer|purchase)\b",
         ],
         mask=[r"\b(?:won't|will not|wouldn't|would not|never|not|can't|cannot|couldn't)\s+(?:\w+\s+)?(?:buy|order|purchase|use|recommend|get)\b",
               r"\brecommend\w*\s+(?:\w+\s+){0,6}(?:save (?:their|your) money|avoid|stay away|not (?:buy|use|to)|look elsewhere|an? (?:alternate|alternative|different)|another (?:brand|product)|go with (?:another|a different)|skip)\b"]),

    # ================================ CONTEXT =====================================
    dict(id="long_time_user", label="Long-time user (context)",
         level1="Loyalty & trust", polarity="context", journey="4 Long-term", categories=None,
         definition="Reviewer says they have used the product for years. Not good or bad by "
                    "itself: used to see how often loyal customers complain.",
         include=[
             r"\b(?:been|have been|has been|i've been|we've been)\s+(?:using|buying|feeding|ordering|giving|getting|purchasing)\s+(?:\w+\s+){0,4}(?:for|since)\s+(?:years|\d+|many|several|a long|over|almost|nearly|two|three|four|five|six|seven|eight|nine|ten|a few years|20\d\d)\b",
             r"\b(?:using|used|use|buying|bought|buy|feeding|fed|feed|ordering|ordered|order|purchasing|purchased|giving|gave|been on|had (?:him|her|them|my \w+) on)\s+(?:it|this|these|them|this (?:food|litter|product|brand|collar|stuff)|the (?:food|litter|product|brand))?\s*(?:for|over|since)\s+(?:many |several |over |almost |nearly |the past |the last |about |at least )?(?:\d+|two|three|four|five|six|seven|eight|nine|ten|many|several|a few|years|20\d\d)\s*(?:years|yrs|\+)?\b",
             r"\b(?:has|have|had)\s+been\s+on\s+(?:it|this|this food)\s+(?:for|since)\b",
             r"\b(?:long[- ]?time|longtime|loyal|regular|years[- ]long)\s+(?:customer|buyer|user|fan)\b|\b(?:always|only ever)\s+(?:buy|use|feed|order|get|trust)\b|\bthe only (?:one|brand|food|litter|product) (?:i|we) (?:buy|use|feed|trust|order)\b",
         ],
         mask=[]),
]

CONTRACTIONS = re.compile(
    r"\b(dont|doesnt|didnt|wont|cant|isnt|wasnt|wouldnt|couldnt|shouldnt|havent|hasnt|arent|werent|ive)\b")
_FIX = {"dont": "don't", "doesnt": "doesn't", "didnt": "didn't", "wont": "won't", "cant": "can't",
        "isnt": "isn't", "wasnt": "wasn't", "wouldnt": "wouldn't", "couldnt": "couldn't",
        "shouldnt": "shouldn't", "havent": "haven't", "hasnt": "hasn't", "arent": "aren't",
        "werent": "weren't", "ive": "i've"}  # not "ill"/"id"/"im": real words


def normalize(text):
    """Lower-case, unify quotes, restore apostrophes, collapse spaces."""
    t = str(text).lower().replace("’", "'").replace("‘", "'").replace("`", "'")
    t = CONTRACTIONS.sub(lambda m: _FIX[m.group(1)], t)
    return re.sub(r"\s+", " ", t)


def compile_theme(theme, category):
    """Return (mask regex or None, include regex or None, include_raw regex or None) for one category."""
    if theme["categories"] and category not in theme["categories"]:
        return None
    inc = []
    for item in theme["include"]:
        pat, cats = (item if isinstance(item, tuple) else (item, None))
        if cats is None or category in cats:
            inc.append(f"(?:{pat})")
    mask = theme.get("mask") or []
    raw = theme.get("include_raw") or []
    return (re.compile("|".join(f"(?:{m})" for m in mask)) if mask else None,
            re.compile("|".join(inc)) if inc else None,
            re.compile("|".join(f"(?:{r})" for r in raw)) if raw else None)


SHORT = {  # short names for charts and the dashboard
    "pet_rejects": "Pet refuses it", "digestive_upset": "Digestive upset", "got_sick": "Got sick / vet visit",
    "skin_reaction": "Skin reaction", "ineffective": "Doesn't work", "odor_control_fail": "Odor not controlled",
    "dusty": "Dusty", "tracking_mess": "Tracks / messy", "clumping_fail": "Poor clumping",
    "bad_smell": "Bad smell / strong scent", "changed_inconsistent": "Formula changed / bad batch",
    "contamination_defect": "Spoiled / defective", "price_value": "Too expensive",
    "listing_mismatch": "Not as described", "damaged_packaging": "Arrived damaged",
    "delivery_problem": "Late / short delivery", "authenticity": "Counterfeit worry",
    "hard_to_use": "Hard to use", "returns_service": "Can't return / service",
    "safety_concern": "Safety scare / recall", "wears_off": "Wears off too soon",
    "texture_size": "Texture / kibble size", "pet_loves": "Pet loves it",
    "health_benefits": "Health benefits", "good_digestion": "Good digestion", "effective": "Works",
    "odor_control_good": "Great odor control", "low_dust_tracking": "Low dust / tracking",
    "clumps_well": "Clumps well", "good_value": "Good value", "convenient_delivery": "Convenient delivery",
    "recommend_rebuy": "Would buy again", "long_time_user": "Long-time user",
}


def codebook_table():
    """The codebook as rows, for docs and the dashboard."""
    import pandas as pd
    return pd.DataFrame([{
        "theme_id": t["id"], "theme": t["label"], "short_name": SHORT[t["id"]], "group": t["level1"], "polarity": t["polarity"],
        "journey_stage": t["journey"], "applies_to": ", ".join(t["categories"]) if t["categories"] else "All",
        "definition": t["definition"], "n_rules": len(t["include"]) + len(t.get("include_raw") or []),
        "n_masks": len(t.get("mask") or []),
    } for t in THEMES])
