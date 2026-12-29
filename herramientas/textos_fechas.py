"""Lo que dicen los cinco en las fechas señaladas y en lo que solo les pasaba a las
chicas (herramientas/eventos_fechas.py). Cada escena pide su texto por su nombre.

Las chicas dicen casi siempre lo mismo: qué día es, qué traen o adónde ir. Aquí
igual, cada uno a su manera: Harris y sus cartas, Gray y sus animales, Jeff y la
panadería vacía, Cliff y Cain, Kai a gritos. Lo de los fuegos de Cliff sale de
Harvest Moon Girl (el pueblo donde vivió, y lo de vivir como ellos).
"""
from textos_base import C, G, H, J, K, W, juego, narra

MAL = narra("I feel a little|sick today... // Am I just tired?", "el juego si caes enfermo (casa 0) y María 100")

FECHAS = {
    "Harris": {
        # Tu cumpleaños. Sabe el día como Elli: por tu abuelo.
        "cumple_hola": H("<1>Today is your|birthday, right? // Your grandpa|told me about it|a long time ago.", "Elli ahí (visita 342)"),
        "cumple_da": H("<2>I went by the|bakery on my|way. Here.", "nuestra, con su ruta"),
        "cumple_come": H("<2>Happy birthday,|[PLAYER_NAME].", "Popuri ahí (visita 268)"),
        "cumple_mas": H("<3>I always bring|gifts from other|people. // This is the|first time I|bring my own.", "nuestra, de cartero"),
        "cumple_adios": H("<1>Please take it|easy today.", "Harris 23"),
        # Acción de Gracias.
        "gracias_da": H("<1>Hello. Today is|the Thanksgiving|Festival. // <3>I, I baked this|myself. It's my|first cake.", "Popuri ahí (visita 243)"),
        "gracias_come": H("<3>...Is it all|right?", "Karen en la cena (casa 65)"),
        "gracias_adios": H("<2>Thank you for|everything. // <1>Well, I'll be|going back to|work.", "mercado 36"),
        # Los fuegos.
        "fuegos_si": H("<2>Oh, good! Let's|watch from the|beach.", "el repartidor (visita 119): se ven desde la playa"),
        "fuegos_no": juego("farmVisits", 503),
        "fuegos_antes": H("<1>I finished work|early today. // <2>I ran all the|way.", "nuestra"),
        "fuegos_mira": H("<2>...Beautiful. // You can see them|in the sky and|in the sea.", "Karen ahí (playa 3)"),
        "fuegos_acaba": H("<1>Oh, it's over. // <3>Uhmm...I bought|some sparklers.", "Ann ahí (rancho 42) y María (visita 163)"),
        "fuegos_bengala": H("<2>I hope we can do|this together|again next year.", "María ahí (visita 164)"),
        # La Noche de las Estrellas.
        "estrellas_si": H("<2>Thank you! It's|not far.", "nuestra"),
        "estrellas_no": H("<1>I see. Please|don't catch a|cold.", "nuestra"),
        "estrellas_camino": H("<1>I walk on this|road every day. // But I never stop|to look up.", "nuestra, de cartero"),
        "estrellas_cielo": H("<2>There are many|more stars than|usual.", "Elli ahí (pueblo 94)"),
        "estrellas_deseo": H("<3>I made a wish. // ...No, I can't|tell you!", "Popuri ahí (monte 32)"),
        # El primer amanecer del año.
        "alba_si": H("<2>I'm so happy... // Let's go to the|mountain, then.", "nuestra"),
        "alba_no": H("<1>I see. Well,|happy New Year.", "Harris en su tarjeta"),
        "alba_frio": H("<1>It's cold, but|the air feels|good.", "María ahí (pueblo 157)"),
        "alba_sol": H("<2>How beautiful... // Happy New Year,|[PLAYER_NAME].", "María ahí (pueblo 161)"),
        "alba_cartas": H("<3>Today I have so|many cards to|deliver. // I wanted to tell|you first.", "nuestra, de cartero"),
        # Se tuerce el tobillo en el camino.
        "tobillo_ay": H("<3>Ouch... I, I|twisted my|ankle. // I still have|mail to deliver.", "Ann ahí (camino 34)"),
        "tobillo_a": H("<3>S—sorry. Am I|heavy?", "Kai con Karen (viña 6)"),
        "tobillo_b": H("<1>Thank you. I'll|wait right here.", "nuestra"),
        "tobillo_gracias": H("<2>I'm OK now. // Thanks to you,|the mail will be|on time.", "nuestra, de cartero"),
        # Resfriado y trabajando.
        "malo_hola": H("<3>Cough, cough... // <1>Oh, hello. It's|only a little|cold. // The mail can't|wait.", "Popuri ahí (pueblo 209)"),
        "malo_a": H("<1>I'll rest when|I'm finished. // <3>...Now? O—OK.", "nuestra"),
        "malo_b": H("<3>But it's|raining... // <2>Then, only the|last letters.|Thank you.", "nuestra"),
        "malo_gracias": H("<2>It's very kind|of you. I feel|better already.", "Popuri ahí (pueblo 210)"),
        # Esperáis un bebé: te levantas mal y os lo dice la partera.
        "partera_mal": MAL,
        "partera_vamos": H("<3>Are you OK? You|look pale. // <1>Let's go and see|the midwife. The|mail can wait.", "la de las pociones (8) y la partera, que también cura (casa 206)"),
        "partera_bebe": H("<3>A baby...? Our|baby? // <2>I'm so happy...", "María y Elli ahí (pueblo 2, 2 y 6)"),
        # Se ha ido de casa y vas a buscarlo.
        "vuelve_pena": H("<3>I wrote to you|every day. // But I didn't|send them...", "nuestra, de cartero"),
        "vuelve_si": H("<2>I'm sorry. Thank|you for coming.|Let's go home.", "Elli ahí (pueblo 227)"),
        "vuelve_no": H("<1>...I see. Please|take care.", "nuestra"),
    },
    "Gray": {
        "cumple_hola": G("<1>......It's your|birthday. // Don't ask how I|know.", "nuestra, a su manera"),
        "cumple_da": G("<1>It's milk from|this morning.|Drink.", "nuestra, con sus vacas"),
        "cumple_come": G("<2>......Happy|birthday.", "nuestra"),
        "cumple_mas": G("<3>That cow only|gives good milk|once a year. // ......I saved it|for you.", "nuestra, con sus vacas"),
        "cumple_adios": G("<1>That's all. // Get back to|work. // ......No. Rest|today.", "Gray 39"),
        "gracias_da": G("<1>......It's|Thanksgiving. // <3>Here. Don't say|anything.", "nuestra"),
        "gracias_come": G("<1>Ann helped me. // ......A little.", "nuestra, con su hermana"),
        "gracias_adios": G("<2>......Thanks.|For everything.", "nuestra"),
        "fuegos_si": G("<2>......Good.", "nuestra"),
        "fuegos_no": juego("farmVisits", 509),
        "fuegos_antes": G("<1>My dad and Ann|went into town.", "Ann ahí (rancho 41)"),
        "fuegos_mira": G("<2>......Not bad.", "nuestra"),
        "fuegos_acaba": G("<1>......It's over. // The horses don't|like the noise. // <3>...Ann left some|sparklers.", "Ann ahí (rancho 42 y 43)"),
        "fuegos_bengala": G("<2>......I like|these better. // They're quiet.", "nuestra, lo que piensa de hablar (Gray 48)"),
        "estrellas_si": G("<2>......OK. Follow|me.", "nuestra"),
        "estrellas_no": G("<1>......OK.", "nuestra"),
        "estrellas_camino": G("<1>Nobody comes|here at night.", "Karen ahí (visita 444)"),
        "estrellas_cielo": G("<1>......Did you|make a wish?", "Popuri ahí (monte 32)"),
        "estrellas_deseo": G("<3>......I did. // Don't ask.", "nuestra"),
        "alba_si": G("<2>......Don't fall|asleep.", "nuestra"),
        "alba_no": G("<1>......Good|night.", "nuestra"),
        "alba_frio": G("<1>......Here it|comes.", "nuestra"),
        "alba_sol": G("<2>I see it every|morning, with|the animals. // ......Today it's|different.", "Ann ahí (pueblo 198 y 199)"),
        "alba_cartas": G("<3>Let's do our|best this year. // ......You, too.", "María ahí (pueblo 158)"),
        "tobillo_ay": G("<1>......It's|nothing. // <3>...Ouch.", "nuestra"),
        "tobillo_a": G("<3>......I can walk|by myself. // ......Slower.", "nuestra"),
        "tobillo_b": G("<1>Don't call Ann. // ......She'll|laugh.", "nuestra, con su hermana"),
        "tobillo_gracias": G("<1>......I was|looking the|other way. // <3>At you. // ......Thanks.", "nuestra"),
        "malo_hola": G("<1>......Don't come|close. It's a|cold. // The animals|can't wait.", "nuestra, con sus animales"),
        "malo_a": G("<3>......You sound|like Ann. // OK. I'll sleep.", "nuestra, con su hermana"),
        "malo_b": G("<2>......The brush|is over there. // The cows know|you. Go on.", "nuestra, con sus animales"),
        "malo_gracias": G("<1>......They look|happy. // <2>Good work.", "nuestra"),
        # Esperáis un bebé: te levantas mal y os lo dice la partera.
        "partera_mal": MAL,
        "partera_vamos": G("<1>......You're|pale. // Let's go to the|midwife. Now.", "nuestra, a su manera"),
        "partera_bebe": G("<3>......A baby? // <2>......Good.", "María ahí (pueblo 2, 2)"),
        # Se ha ido de casa y vas a buscarlo.
        "vuelve_pena": G("<3>......I should|have said|something. // I'm not good at|it.", "Gray 48"),
        "vuelve_si": G("<2>......Let's go|home.", "Elli ahí (pueblo 226)"),
        "vuelve_no": G("<1>......OK.", "nuestra"),
    },
    "Jeff": {
        "cumple_hola": J("<1>Today is your|birthday, right?|Here you go.", "Elli ahí (visita 342)"),
        "cumple_da": J("<1>I made the cream|myself. Try it.", "Jeff 87"),
        "cumple_come": J("<1>Happy birthday,|[PLAYER_NAME]!", "Popuri ahí (visita 268)"),
        "cumple_mas": J("<3>To tell the|truth, I made|four of them! // <2>I ate the other|three...", "Jeff 86, que se come los que le salen mal"),
        "cumple_adios": J("<1>I can't leave|the bakery empty|for long.", "Jeff 20"),
        "gracias_da": J("<1>Today everybody|comes to buy a|cake. // I saved the best|one for you.", "Elli ahí (visita 306)"),
        "gracias_come": J("<2>I always wonder|who the cakes|are for. // <1>Today I know.", "nuestra, de panadero"),
        "gracias_adios": J("<3>Oh, I have to|bake some more!", "nuestra"),
        "fuegos_si": J("<1>Good. I'll close|early today.", "Jeff 20"),
        "fuegos_no": J("<2>Is that so? // <1>Then I'll clean|the kitchen.", "Jeff 51"),
        "fuegos_antes": J("<1>You can see them|very well from|here. // <2>And nobody comes|to buy bread|now.", "nuestra, con su panadería vacía"),
        "fuegos_mira": J("<3>Wow! That was a|big one!", "nuestra"),
        "fuegos_acaba": J("<2>Oh, it's over. // <1>I have some|sparklers, too.", "Elli ahí (pueblo 33)"),
        "fuegos_bengala": J("<1>When I light|sparklers I|really feel like // it's summer.", "Elli ahí (pueblo 34)"),
        "estrellas_si": J("<3>Really? Then|I'll make some|tea!", "Jeff 36"),
        "estrellas_no": J("<2>Is that so? // <1>Well, good night|then.", "Jeff 51"),
        "estrellas_camino": J("<1>Welcome! // <2>Oh, that's what|I say to the|customers.", "Jeff 2"),
        "estrellas_te": J("<1>It's cold today.|Have some tea.", "Jeff 36"),
        "estrellas_cielo": J("<1>I like cold|nights. // It's so warm|when you come|in.", "Jeff 32"),
        "estrellas_deseo": J("<2>Usually I'm|alone here at|this hour. // <1>...It's nice.", "nuestra, con su panadería vacía"),
        "alba_si": J("<1>Good. I'll bring|some hot tea.", "nuestra"),
        "alba_no": J("<2>I see. // <1>Happy New Year,|then.", "nuestra"),
        "alba_frio": J("<2>This mountain is|very high... // Please wait a|little.", "nuestra, sin aliento"),
        "alba_sol": J("<3>Oh! There it is! // <1>It comes up|slowly, like|bread.", "nuestra, de panadero"),
        "alba_cartas": J("<1>This was a good|year. // I hope the next|one is good,|too.", "Karen ahí (pueblo 182)"),
        "tobillo_ay": J("<3>Ouch! I slipped!|My ankle... // <2>And the fish got|away.", "Elli ahí (monte 197) y Jeff 47"),
        "tobillo_a": J("<2>I'm sorry. I eat|too much cake.", "Jeff en la Cosecha (16)"),
        "tobillo_b": J("<2>Please hurry.|I'm not good at|waiting.", "nuestra"),
        "tobillo_gracias": J("<1>It doesn't hurt|anymore. // Next time, let's|fish where it's|flat.", "nuestra"),
        "malo_hola": J("<2>Welcome...|Cough... // I caught a cold. // I can't even|smell the bread.", "nuestra, de panadero"),
        "malo_a": J("<2>But the|customers... // <1>...Right. There|are no|customers.", "nuestra, con su panadería vacía"),
        "malo_b": J("<3>You'll do it? // <1>Then watch the|bread, please. // Don't let it|burn!", "nuestra, de panadero"),
        "malo_gracias": J("<1>I slept a|little. Thank|you. // <2>...Did anybody|come? // <1>I see...", "nuestra, con su panadería vacía"),
        # Esperáis un bebé: te levantas mal y os lo dice la partera.
        "partera_mal": MAL,
        "partera_vamos": J("<3>Oh, no. You look|so pale... // <1>Tea won't help. // Let's go and see|the midwife.", "nuestra, con su té (Jeff 1)"),
        "partera_bebe": J("<3>A baby!? // <2>What can I say? // <1>...Wonderful.", "Elli ahí (pueblo 2, 6)"),
        # Se ha ido de casa y vas a buscarlo.
        "vuelve_pena": J("<2>I made dinner|and you didn't|come. // It was always|cold when you|came home.", "Elli ahí (pueblo 226)"),
        "vuelve_si": J("<1>But you came for|me. I'm sorry.|Let's go home.", "Elli ahí (pueblo 227)"),
        "vuelve_no": J("<2>Is that so? // <1>...I'll bake|more bread.", "Jeff 51"),
    },
    "Cliff": {
        "cumple_hola": C("<1>Hey. Cain says|it's your|birthday.", "nuestra, con Cain"),
        "cumple_da": C("<1>We found these|in the mountain.|Here.", "nuestra, con Cain"),
        "cumple_come": C("<2>I never stay in|one place. // So I never know|these things.", "Cliff 65, sus viajes"),
        "cumple_mas": C("<3>...Yours, I|know.", "nuestra"),
        "cumple_adios": C("<1>Happy birthday.|See you.", "nuestra"),
        "gracias_da": C("<1>They say it's|the day to give|thanks. // I can't bake.|These are from|the mountain.", "nuestra, con lo que encuentra"),
        "gracias_come": C("<1>Cain didn't want|any. // ......More for|you.", "nuestra, con Cain"),
        "gracias_adios": C("<2>...So, thanks. // For everything.", "nuestra"),
        "fuegos_si": C("<1>Good. Cain|doesn't like the|noise. // It'll be just|us.", "nuestra, con Cain"),
        "fuegos_no": C("<1>Shucks. Well,|you can hear|them from here.", "farmVisits 529"),
        "fuegos_antes": C("<1>A town I used to|live in had|fireworks, too.", "Harvest Moon Girl, los fuegos (Cliff)"),
        "fuegos_mira": C("<2>They shine, and|then they're|gone. // <1>I used to want|to live like|that.", "Harvest Moon Girl, los fuegos (Cliff)"),
        "fuegos_acaba": C("<2>...I'm not so|sure now. // <1>Here. I bought|some sparklers.", "nuestra; y María ahí (visita 163)"),
        "fuegos_bengala": C("<2>These are small,|but you can hold|them.", "nuestra"),
        "estrellas_si": C("<1>Then let's go|after everybody|leaves.", "nuestra; no le gusta la gente (Cliff 13)"),
        "estrellas_no": C("<1>OK. I'll go with|Cain.", "nuestra, con Cain"),
        "estrellas_camino": C("<1>So this is the|church. // It's not as cold|as the cave.", "nuestra; duerme en la cueva"),
        "estrellas_cielo": C("<2>I don't know|what to pray|for. // <1>I already ate|today.", "nuestra, con su ironía"),
        "estrellas_deseo": C("<3>...Maybe for|another year|here.", "nuestra; siempre está a punto de irse (Cliff 30)"),
        "alba_si": C("<1>Good. Cain can|sleep in.", "nuestra, con Cain"),
        "alba_no": C("<1>OK. See you next|year. // ...Ha, ha.", "nuestra, con su ironía"),
        "alba_frio": C("<1>Just in time,|huh?", "Ann ahí (pueblo 197)"),
        "alba_sol": C("<2>It's the same|sun everywhere. // I've seen it in|many places.", "Ann ahí (pueblo 198), con sus viajes"),
        "alba_cartas": C("<3>...But always|alone. // <1>Best of luck in|the new year.", "Cliff ahí (pueblo 194)"),
        "tobillo_ay": C("<2>...Don't laugh.|I fell. // I think I|twisted my|ankle.", "Popuri ahí (monte 20)"),
        "tobillo_a": C("<1>I can walk.|......OK, I|can't.", "nuestra"),
        "tobillo_b": C("<1>Cain is already|looking for|somebody. // ...I hope.", "nuestra, con Cain"),
        "tobillo_gracias": C("<2>When you travel|alone, nobody|picks you up. // <3>...Thanks.", "nuestra, con sus viajes"),
        "malo_hola": C("<2>Cough... // <1>...You found me.|It's just a|cold.", "Popuri ahí (pueblo 209)"),
        "malo_a": C("<1>I am resting. On|a rock.|......OK, OK.", "nuestra, con su ironía"),
        "malo_b": C("<2>You want to|stay? // It's cold here.", "nuestra"),
        "malo_gracias": C("<2>When I got sick|before, I was|always alone. // <1>...This is|better.", "nuestra, con sus viajes"),
        # Esperáis un bebé: te levantas mal y os lo dice la partera.
        "partera_mal": MAL,
        "partera_vamos": C("<1>Hey, you look|pale. // Let's go and see|the midwife. // Can you walk?", "nuestra; en casa, a quien se llama es a la partera (casa 407)"),
        "partera_bebe": C("<3>...A kid? // <1>Did you hear|that, Cain?", "Cliff 56, con Cain"),
        # Se ha ido de casa y vas a buscarlo.
        "vuelve_pena": C("<2>I used to sleep|here alone. It|was OK. // Now it's too|quiet.", "nuestra; dormía en la cueva"),
        "vuelve_si": C("<3>...I'm sorry.|Let's go home. // <1>Cain is hungry,|too.", "nuestra, con Cain"),
        "vuelve_no": C("<1>OK. You know|where I am.", "nuestra"),
    },
    "Kai": {
        "cumple_hola": K("<3>[PLAYER_NAME]!|Happy birthday! // <2>Oh, I wanted to|say it later!", "nuestra, a gritos"),
        "cumple_da": K("<1>It's from our|vineyard! I made|it myself!", "Karen ahí (visita 465)"),
        "cumple_come": K("<1>Is it good? I|picked the|grapes, too!", "nuestra, de viñador"),
        "cumple_mas": K("<3>The Master says|it's the best|one this year! // <2>I said it was|for you...", "Kai 31"),
        "cumple_adios": K("<1>Happy birthday|again!", "nuestra"),
        "gracias_da": K("<1>Today is the|Thanksgiving|Festival! // <3>Thank you!!|Here!", "Popuri ahí (visita 243)"),
        "gracias_come": K("<1>I baked it at|the vineyard. // <2>Now I have to|clean the|kitchen...", "nuestra"),
        "gracias_adios": K("<3>Thank you for|always talking|with me!", "Kai 47"),
        "fuegos_si": K("<3>Great! I know|the best place!", "Ann ahí (rancho 40)"),
        "fuegos_no": K("<2>Oh...... // <1>I'll shout, so|you can hear me!", "nuestra, a gritos"),
        "fuegos_antes": K("<1>I come here|every year! // You can see them|all from here!", "Popuri ahí (visita 232)"),
        "fuegos_mira": K("<3>Wow!! Did you|see that!? The|red one!", "nuestra, a gritos"),
        "fuegos_acaba": K("<2>Oh, it's over... // <1>But I bought|sparklers! Let's|light them!", "Ann ahí (rancho 42) y María (visita 163)"),
        "fuegos_bengala": K("<1>If you don't|move, they burn|longer! // <2>...I always|move.", "Ann ahí (rancho 44)"),
        "estrellas_si": K("<3>Great! It's cold|by the sea! Put|on a coat!", "nuestra"),
        "estrellas_no": K("<2>I see... // <1>I'll pray for|you, too!", "Karen ahí (visita 444)"),
        "estrellas_camino": K("<1>In my hometown|it never snows. // <2>The first time I|saw it, I ate|it.", "nuestra; viene del sur (Kai 10)"),
        "estrellas_cielo": K("<2>My brothers are|looking at the|same stars.", "nuestra, con sus hermanos (Kai 13)"),
        "estrellas_deseo": K("<1>I wrote to them|about you! // <3>...A lot!", "Kai 11"),
        "alba_si": K("<3>I'll stay up all|night!", "Kent ahí (pueblo 189)"),
        "alba_no": K("<2>OK! But next|year, promise!", "nuestra"),
        "alba_frio": K("<2>It's so cold! I|can't feel my|face!", "Popuri ahí (pueblo 164)"),
        "alba_sol": K("<3>There it is!!|Good morning!! // <2>...Do you think|I woke them all|up?", "nuestra, a gritos"),
        "alba_cartas": K("<1>Best wishes for|the new year! // Let's do our|best!", "Kai ahí (pueblo 193) y Kai 71"),
        "tobillo_ay": K("<2>Ouch, ouch... // I fell from a|barrel. My|ankle!", "Karen ahí (viña 3), con sus barriles"),
        "tobillo_a": K("<3>Wow, you're|strong! // <2>I'm heavier than|a wine barrel,|right?", "él con Karen (viña 5 y 6), al revés"),
        "tobillo_b": K("<1>OK! I won't|move! // <2>...Ouch!", "nuestra"),
        "tobillo_gracias": K("<1>I can walk! // <2>Please don't|tell the Master.", "nuestra"),
        "malo_hola": K("<2>...Oh,|[PLAYER_NAME]... // I can't shout|today. I have a|cold.", "nuestra; sin voz"),
        "malo_a": K("<2>But the|wine... // OK. If you say|so.", "nuestra, de viñador"),
        "malo_b": K("<3>You'd help me? // <2>Then clean that|barrel, please.", "nuestra, de viñador"),
        "malo_gracias": K("<1>I'm better! Can|you hear me!? // <2>...Cough.", "nuestra, a gritos"),
        # Esperáis un bebé: te levantas mal y os lo dice la partera.
        "partera_mal": MAL,
        "partera_vamos": K("<2>You look pale!|Are you OK!? // <1>Let's go to the|midwife! Now!", "nuestra, a gritos"),
        "partera_bebe": K("<3>A baby!!? // My gosh!|Everybody! We|have a baby!", "Kai 53"),
        # Se ha ido de casa y vas a buscarlo.
        "vuelve_pena": K("<3>You came to get|me!? // <2>I thought you|didn't like me|anymore...", "Popuri ahí (pueblo 222 y 223)"),
        "vuelve_si": K("<1>I'm sorry! Let's|go home!|Right now!", "Popuri ahí (pueblo 222)"),
        "vuelve_no": K("<2>Oh......", "nuestra"),
    },
}
# Lo que preguntan: a los fuegos, a las estrellas y al amanecer.
PREGUNTAS = {
    "fuegos": [
        H("<1>The Fireworks|Display is|tonight. // <3>Uhmm...shall we|watch it|together?", "María ahí (visita 146)"),
        G("<1>The fireworks|are tonight. // You can see them|from the ranch. // ......Are you|coming?", "Ann ahí (visita 362)"),
        J("<1>Tonight is the|Fireworks|Display. // Why don't we|watch it from my|bakery?", "Elli ahí (visita 290)"),
        C("<1>There are|fireworks|tonight. // I'm going to the|mountain. Why|don't you come?", "Popuri ahí (visita 232)"),
        K("<3>Tonight is the|Fireworks|Display! // <1>You can see it|from the|vineyard! Will // you come?", "Karen ahí (visita 429)"),
    ],
    "estrellas": [
        H("<1>Tonight is the|Star Night|Festival. // <3>Uhmm...shall we|go to look at|the stars?", "María ahí (visita 157)"),
        G("<1>It's the Star|Night Festival. // ......There's a|good place in|the mountain. // Are you coming?", "Popuri ahí (visita 244)"),
        J("<1>Tonight is the|Star Night|Festival. // <2>Everybody goes|to church... // <1>Why don't you|come to the|bakery?", "Karen ahí (visita 444)"),
        C("<1>It's the Star|Night Festival. // I've never been|to one. Want to|come with me?", "nuestra"),
        K("<1>Tonight is the|Star Night|Festival! // At home we go to|the sea to pray.|Will you come?", "Karen ahí (visita 444)"),
    ],
    "alba": [
        H("<1>It's the last|day of the year. // <3>Uhmm...do you|want to watch|the sunrise // together?", "María ahí (pueblo 155)"),
        G("<1>......It's the|end of the year. // I'm going to see|the sunrise. // ......You, too?", "nuestra"),
        J("<1>[PLAYER_NAME],|why don't we go|to watch the // sunrise on New|Year's Day?", "Elli ahí (pueblo 167)"),
        C("<1>Say, aren't you|going to watch|the sunrise? // On top of the|mountain. With|me.", "Ann ahí (pueblo 195)"),
        K("<1>[PLAYER_NAME]!|Let's go and|watch the first // sunrise of the|year!", "Karen ahí (pueblo 200)"),
    ],
}
PREGUNTAS["vuelve"] = [
    H("<3>Oh,|[PLAYER_NAME]... // <1>I still have|some mail to|deliver.", "nuestra, de cartero"),
    G("<1>......What? // The animals are|eating.", "nuestra, con sus animales"),
    J("<2>Welcome... // Oh, it's you.", "Jeff 2"),
    C("<1>...You found me. // I said don't|look for me.", "nuestra; lo dice su nota"),
    K("<2>...Oh, it's you. // I'm not going to|shout. I'm sad.", "nuestra; sin gritos"),
]
# --- De casado ---
# Si caes en cama te cuida él (en la visita de María, casa 1 y 2).
CUIDA = [
    H("<3>Please don't get|up. The mail can|wait today. // <1>This is soup,|and this is|medicine from // the Potion Shop.", "María ahí (casa 1 y 158)"),
    G("<1>......Don't get|up. // I took care of|the animals. // This is soup.|Eat.", "María ahí (casa 1 y 158), con sus animales"),
    J("<1>I closed the|bakery today. // <2>I don't think|anybody will|come... // <1>Here, soup and|medicine.", "María ahí (casa 1 y 158), con su panadería vacía"),
    C("<1>Don't move. When|animals are|sick, they rest. // This is soup.|......It's not|bad.", "Cliff cuando caes enfermo"),
    K("<2>Are you OK!? // Oh, sorry. I'll|be quiet... // <1>I made some|soup! It's hot!", "Kai cuando caes enfermo"),
]
CUIDA_ADIOS = [
    H("<2>I'll take care|of the farm.|Sleep well.", "María ahí (casa 2)"),
    G("<3>......Get well|soon.", "nuestra"),
    J("<1>If you want tea,|just call me.", "Jeff 36"),
    C("<2>I'll be right|here. // ...Where else?", "nuestra, con su ironía"),
    K("<3>Get well soon! // <2>...I'll shout|outside.", "nuestra, a gritos"),
]
# La cena de Acción de Gracias (casa 56 a 65).
TARTA_DA = [
    H("<2>Here you go. I|got up early to|bake it.", "María ahí (casa 56)"),
    G("<1>......It's|Thanksgiving. // Cake. Eat.", "nuestra"),
    J("<1>Here you go. // This one is not|for the shop.", "Elli ahí (casa 60)"),
    C("<1>I never baked a|cake before. // ...It looks like|one.", "Ann ahí (casa 62)"),
    K("<3>The smell of a|cake baking is|something // special! Here!", "Karen ahí (casa 64)"),
]
TARTA_COME = [
    H("<3>How was it? Am I|getting any|better?", "María ahí (casa 57)"),
    G("<3>......Was it|good?", "Karen ahí (casa 65)"),
    J("<1>Is it too|sweet?", "Elli ahí (casa 61)"),
    C("<2>You ate it. // <1>...Thanks.", "nuestra"),
    K("<1>Was it good? Did|I put too much|wine in it?", "Karen ahí (casa 65)"),
]
# La nota que deja si no le haces caso (casa 216 a 479), y si hay bebé.
NOTA = [
    narra("Dear|[PLAYER_NAME],|I'm going away // for a while.|You can find me|on the road. // Please don't|worry. Harris", "la de María (casa 216)"),
    narra("Going back to|the ranch. Gray", "la de Popuri (casa 283)"),
    narra("I'm a little|tired. I'm going|back to the // bakery for a|while. There is|bread on the // table. Jeff", "la de Elli (casa 355)"),
    narra("I'm going away|for a while.|Don't look for // me in the cave.|Cliff", "la de Ann (casa 411), con su ironía"),
    narra("Dear|[PLAYER_NAME].|I'm going back // to the vineyard!|You don't care|about me! Kai", "la de Karen (casa 479)"),
]
NOTA_BEBE = [narra(t[1].rstrip().rsplit(r, 1)[0].rstrip() + W + "\nThe baby is with\nme.\n" + r, t[2]) for r, t in zip(FECHAS, NOTA)]
MENU_VUELVE = ("mod", "Let’s go home\nI’ll come later", "pueblo 226")
# Estas dos las dice al preguntarte cómo ayudarle: las abre el mismo diálogo.
PREGUNTAS["tobillo"] = [FECHAS[r].pop("tobillo_ay") for r in FECHAS]
PREGUNTAS["malo"] = [FECHAS[r].pop("malo_hola") for r in FECHAS]
MENU_TOBILLO = ("mod", "Help him walk\nGet somebody", "camino 35")
MENU_MALO = ("mod", "Go to bed\nI’ll help you", "las respuestas")
# El sueño: narrado, sin cara, como los de ellas (casa 144, 223, 288, 359 y 425). Harris,
# Gray y Jeff, de cuando ibas a ver a tu abuelo; Cliff y Kai, de paso.
SUENOS = [
    narra("”I'm a mailman!|Here is a letter|for you!” // ......A leaf...? // ”There's nothing|written on it.” // ”It says, come|back next|summer!” // ...The boy was|carrying a big|bag... // ...He was waving|for a long|time... // ...That was...", "como el de María (casa 144)"),
    narra("”Quiet. It's|coming.” // ......A barn...? // ”Look! It's|standing up!”|”Don't shout.” // ...The little|horse was still|wet... // ”You're crying.”|”I'm not.” // ...The boy|turned around... // ...That was...", "como el de Ann (casa 359)"),
    narra("”Here you go. I|made it.” // ......Sugar and|water...? // ”Is it good?”|”......” ”I knew|it.” // ...He ate it all|himself... // ”When I have my|own shop, come|and buy bread.” // ...We promised,|and then...... // ...That was...", "como el de Elli (casa 288)"),
    narra("”Do you live|here?” ”No. We|leave tomorrow.” // ...The boy was|hiding something|in his hands... // ”Listen. It's|moving.” // ......An egg...? // ”When it flies,|I'll come back|and show you.” // ...The next day|there was nobody|there...", "como el de Ann (casa 359), con el huevo de Cain (Cliff 69)"),
    narra("”Hey! Over|here!” // ...A boy was|waving from a|boat...... // ”Catch!” // ...They flew|over the|water... // ...Oranges? // ”What's your|name!?” // ...The wind was|strong. I didn't|hear his answer. // ...I can still|remember that|smell...", "como el de Popuri (casa 223), con sus naranjas (Kai 11)"),
]
