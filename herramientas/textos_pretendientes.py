"""Textos del mod (en inglés, como el juego).

Reglas, por este orden:
  1. Si el rival ya lo dice en HM64 y sirve para un marido, se enseña esa misma
     frase desde la ROM (juego("harris", 62)): el mod solo guarda su número.
  2. Si no, sus palabras del original o las de las esposas en esa misma escena,
     con lo mínimo para unirlas. Cada texto lleva al lado de dónde sale.
  3. Solo donde no hay nada, una frase nuestra dicha como habla él:
       Harris  educado y modesto; cartas, correo; tartamudea si se pone nervioso;
               casi nunca exclama.
       Gray    seco y corto; la mitad de sus frases empiezan con puntos, no todas;
               nunca exclama; solo se alarga con los animales y la cocina.
       Jeff    tranquilo y reflexivo; el té lo hace él y los pasteles, Elli;
               «What can I say?»; malo en deportes.
       Cliff   viajero; irónico, desconfía de las palabras; Cain, la caza,
               la Montaña de la Luna.
       Kai     entusiasta, del sur, viticultor; exclama mucho.
  4. La cara es la que el original usa para esa emoción:
       Harris 1 normal, 2 contento, 3 apurado
       Gray   1 serio (casi siempre), 2 medio sonríe, 3 colorado
       Jeff   1 amable, 2 pensativo o apenado, 3 sorprendido, 4 agotado
       Cliff  1 normal (también contento), 2 serio, 3 incómodo, 4 no se usa
              (cara hinchada de un bofetón)
       Kai    1 animado, 2 apenado o serio, 3 feliz o con vergüenza
  5. Nada de Mineral Town ni de sus oficios en BTN, y nada que diga si quien
     juega es chico o chica (wife, husband, guy, lady...).

Escribe mod/src/textos_pretendientes.h. Comprueba que ninguna línea pasa de 16
letras visibles ([PLAYER_NAME] cuenta 6), que no hay más de 3 líneas seguidas
sin espera (salvo los textos del final de la boda, que van en la ventana grande
de 5 líneas, como los del juego) y que las palabras existen en el juego.

Uso (desde la raíz del repositorio):
  python3 -B herramientas/textos_pretendientes.py <decomp> <baserom.us.z64>
Con --hoja <salida.json> escribe además la lista completa para repasarla.
"""
import json
import re
import sys
import types
from pathlib import Path

from textos_base import C, G, H, J, K, RIVALES, W, di, juego
from textos_fechas import (CUIDA, CUIDA_ADIOS, FECHAS, MENU_MALO, MENU_TOBILLO, MENU_VUELVE, NOTA, NOTA_BEBE, PARTERA_DICE, PREGUNTAS, SUENOS, TARTA_COME,
                           TARTA_DA)


# Cumpleaños y aniversario: la cena que el juego hace con la esposa (casa 13, 14 y
# 15, las de Popuri), dicha por tu marido, y el cumpleaños de él.
CENA = {
    "pregunta": [
        H("<1>[PLAYER_NAME], do|you know what|day it is?", "Popuri en esa escena (casa 258)"),
        G("<1>...Hey. You know|what day it is?", "la de Popuri (casa 258), más seca"),
        J("<1>Today is|special. // Do you remember|what day it is?", "María en esa escena (casa 182)"),
        C("<1>Well, what day|do you think it|is?", "Ann en esa escena (casa 386)"),
        K("<1>Hi! Guess what|day it is!", "Karen en esa escena (casa 457)"),
    ],
    "acierta": [
        H("<2>Yes, I'm so glad|you remembered.", "María en esa escena (casa 184)"),
        G("<2>......Right. // <1>Sit down.", "Ann en esa escena (casa 388), más seca"),
        J("<3>Ha, ha, that's|right.", "Elli en esa escena (casa 336) y Jeff 35"),
        C("<1>Correct. I had|to think about|it, too.", "Ann en esa escena (casa 388), a su manera"),
        K("<3>Yes! You|remembered!", "Karen en esa escena (casa 459)"),
    ],
    "olvida": [
        H("<3>Oh...You|forgot...?", "María en esa escena (casa 185)"),
        G("<1>......Never|mind. Eat.", "Gray 21"),
        J("<2>Hmph...You|work so hard|you forgot.", "Elli en esa escena (casa 337) y Jeff 55"),
        C("<1>You forgot? // ...It's OK. I|forget my own|birthday.", "nuestra, con su vida de viajero (Cliff 4)"),
        K("<2>What? You don't|remember? // <1>You must be|tired. Come and|eat.", "Ann en esa escena (casa 389), a su manera"),
    ],
    "tuyo": [
        H("<1>Happy birthday,|[PLAYER_NAME]. // <2>I made the dish|my grandma often|cooked.", "Harris 42, su receta"),
        G("<1>It's your|birthday. // ...I made|omelets.", "Gray 31 y 33"),
        J("<1>Happy birthday.|I made the cake|myself. // <4>I can't raise my|hand.", "Jeff 87"),
        C("<1>It's your|birthday, so I|went hunting. // Cain fell|asleep, so it's|vegetables.", "Cliff 4 y 70"),
        K("<3>Happy birthday,|[PLAYER_NAME]! // <1>I brought wine|to celebrate|with.", "Karen en tu cumpleaños (visitas 465 y 467)"),
    ],
    "aniversario": [
        H("<1>Today is our|anniversary. // <2>I ran all day|with the mail so|I could cook.", "María en esa escena (casa 186) y Harris 16"),
        G("<3>...It's our|anniversary. // <1>What? Eat before|it gets cold.", "nuestra, con su manera de cambiar de tema (Gray 65)"),
        J("<1>It's our|anniversary. // <2>A year passes in|a flash. Isn't|it amazing?", "Jeff 12"),
        C("<1>It's our|anniversary. // I've never been|in one place|this long.", "Cliff 2 y 65"),
        K("<3>It's our|anniversary! // <1>I cooked what we|eat down south.", "Popuri en esa escena (casa 262) y Kai 10"),
    ],
    "bebe": [
        H("<2>It's|[BABY_NAME]'s|birthday. // <1>Let's celebrate|the health of|our child.", "María en esa escena (casa 203)"),
        G("<1>It's|[BABY_NAME]'s|birthday. // <2>...Kids grow as|fast as calves.", "nuestra, con sus animales"),
        J("<1>Today is|[BABY_NAME]'s|birthday. The // cake is ready,|so let's eat.", "Elli en esa escena (casa 350)"),
        C("<1>It's|[BABY_NAME]'s|birthday. // Sorry about the|cake. Cain was|hungry.", "nuestra, con Cain"),
        K("<3>It's|[BABY_NAME]'s|birthday! // <1>The sapling I|planted has|grown too.", "Popuri en esa escena (casa 277) y Kai 55"),
    ],
    "suyo_dice": [
        H("<2>There was a|letter for me in|the mail today. // <1>It's my|birthday.", "nuestra, de cartero (Harris 10)"),
        G("<1>...It's my|birthday today. // That's all.", "nuestra, a su manera (Gray 24)"),
        J("<2>Today is my|birthday. // Everything|speeded up after|I turned 20.", "Jeff 12"),
        C("<1>I think today is|my birthday. // Or was it|yesterday...?", "nuestra, con su vida de viajero"),
        K("<1>Today is my|birthday! // Back home they|always forgot.|Too many kids!", "Kai 13 y 28"),
    ],
    "suyo_regalo": [
        H("<2>Wow, a birthday|present! Thank|you very much.", "Harris 38 y Karen 46"),
        G("<3>A present...?|......Thanks.", "Ann 140, más seca"),
        J("<1>What? A birthday|gift? Oh, thank|you.", "Elli 76 y Jeff 53"),
        C("<1>For me? Cain|didn't give me|anything.", "Cliff 75"),
        K("<3>Thank you very|much! I'm up in|the clouds!", "Kai 36 y 43"),
    ],
}
CENA_MENU = [("mod", "His birthday\nMy birthday\nChild’s Bday\nAnniversary", "el menú de esa escena (casa 259), con «His»")]

# Al darle la pluma azul con amistad 201 o más: acepta.
ACEPTA = [
    H("<3>Oh, uhmmm.....|For me? // I wrote you a|letter, but I|never sent it. // <2>Yes! Let's get|married!", "Harris 40 y 48"),
    G("<3>I'm a poor|talker. // <2>...OK. Let's get|married.", "Gray 52"),
    J("<3>Huh! You|surprised me. Is|that for me? // <1>What can I say?|Yes. Let's get|married.", "Jeff 58 (su reacción a la pluma) y 62"),
    C("<2>If you have|something to|protect, you // feel uneasy.... // <1>But I won't run|anymore. Let's|get married.", "Cliff 11 y 50"),
    K("<3>My gosh! Is that|for me!? // <1>Yes! I'll do my|best! Let's get|married!", "Kai 53 y Fiesta de la Siembra 77"),
]

# Al darle la pluma sin amistad suficiente (y sin estar casado con su chica).
RECHAZA = [
    H("<3>Oh, uhmmm.....|I'm sorry, but I|can't take this.", "Harris 40 y 41"),
    juego("gray", 28),
    juego("jeff", 57),
    C("<2>Sorry... I don't|know when I'll|leave here.", "Cliff 30 y 73"),
    K("<1>That's what you|use to propose|marriage in // these parts. // <2>Oh, I'm|sorry...", "Kai 40 (su reacción a la pluma) y visita 537"),
]

# Prometidos (de la pedida a la boda, el domingo siguiente).
PROMETIDO = [
    H("<2>The wedding is|on Sunday. I'm|really looking // forward to it.", "Harris 65"),
    G("<1>...Sunday, huh. // ...Do I look|happy? Is it|showing on my // face?", "Gray 42"),
    J("<2>The wedding is|on Sunday...I'm|just a bundle of // nerves.", "Jeff 69"),
    C("<1>......You know,|we're getting|married Sunday. // I still feel|anxious, but I|figured I had to // face the music.", "visita 532 de Cliff"),
    K("<3>The wedding is|on Sunday! My|gosh, I'm // already so|nervous!", "Kai 53"),
]

# Casados. Primero, sus frases de casado del original (nadie más las oye: solo
# salen si se casa con su chica, y tu marido no lo hace).
CASADO = [
    [
        juego("harris", 62),
        H("<2>Marriage is a|good thing. You|have someone to // see you off in|the morning and|to welcome you // back at night.", "Harris 70, sin la pregunta del principio"),
        juego("harris", 73),
        H("<3>I'm writing you|a letter, but I|keep rewriting // it...I don't|know how many|times now.", "Harris 48"),
    ],
    [
        G("<1>So this is my|home now. // <2>...Not bad.", "nuestra; «Not bad» es Fiesta de la Vaca 20"),
        G("<1>Our meals? I do|all the cooking. // Do you like...|omelets? They're|good.", "Gray 33 y 31"),
        juego("gray", 57),
        G("<1>Raising animals|is a lot of|work. // If you need|help, tell me.", "Gray 19"),
    ],
    [
        juego("jeff", 62),
        J("<1>When you're|tired, I'll make|you some tea. // The secret is to|make it with|love.", "Jeff 5 y 15"),
        juego("jeff", 67),
        J("<1>I'm glad I|realized my|feelings. Thanks // to you,|[PLAYER_NAME].", "Jeff 65"),
    ],
    [
        juego("cliff", 50),
        C("<1>Cain seems to|like it here. // All we do is eat|and sleep. Ha,|ha, ha.", "Cliff 70 y 68"),
        juego("cliff", 32),
        C("<1>I'm not used to|sleeping in a|bed. // ...It's so soft.", "nuestra, con su vida de viajero (Cliff 2 y 65)"),
    ],
    [
        juego("kai", 46),
        juego("kai", 66),
        K("<1>I have four|brothers. // We had to fight|over dinner|everyday!", "Kai 13 y 28"),
        juego("kai", 65),
    ],
]

# Lo que ya dice cada día y también vale para tu marido (estaciones, tiempo,
# su trabajo...): una vez sí y otra no, el mod se lo deja decir.
VALE = {
    "Harris": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36],
    "Gray": [22, 24, 25, 32, 34, 36, 37, 46],
    "Jeff": [1, 3, 5, 6, 7, 8, 10, 11, 12, 13, 14, 15, 16, 17, 20, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 40, 41, 78, 88, 89, 90],
    "Cliff": [3, 5, 6, 8, 27, 31, 32, 34, 62, 63, 64, 65, 66, 68, 69, 70],
    "Kai": [2, 5, 6, 7, 10, 11, 12, 13, 16, 17, 18, 19, 20, 21, 22, 23, 25, 26, 32, 33, 34, 52, 62, 63, 76],
}

# Final de la boda (ventana grande, como «Married with Maria on the...»).
BODA = [("mod", f"Married with\n{r} on the\n[DATE_NUMBER] day of\nthe season of\n[CURRENT_SEASON_NAME]. ", "la de las chicas, con su nombre") for r in RIVALES]

# Noches de pareja (festivales.py): las escenas que el juego hace con la esposa.
# Cada una sigue lo que dicen las esposas en HM64 en esa misma escena.
NOCHES = {
    "barcos_invita": [
        H("<1>Say, would you|like to go to|the Bamboo Float // with me tonight?", "visita 499 de Harris"),
        G("<1>......Are you|free tonight? // It's the Bamboo|Float. Want to|go?", "visita 506 de Gray"),
        J("<1>Umm... Shall we|go to the Bamboo|Float tonight?", "la de Popuri (visita 258), a su manera"),
        C("<1>Hey, they're|floating bamboo|boats tonight. // Want to go have|a look?", "la de Popuri (visita 258), a su manera"),
        K("<1>The Bamboo Float|is tonight. // Would you go|with me?", "visita 535 de Kai"),
    ],
    "acepta": [
        H("<2>Thank you. Well,|let's go.", "visita 502 de Harris"),
        G("<2>...OK. Let's go.", "Gray 61 y Fiesta de la Siembra 65"),
        J("<1>Good! I'll get|ready.", "visita 514 de Jeff y 160 de María"),
        C("<1>All right, let's|go.", "nuestra"),
        K("<1>Thank you! Let's|go.", "visita 536 de Kai"),
    ],
    "rechaza": [
        H("<3>Oh, I'm sorry to|hear that...", "visita 503 de Harris"),
        juego("farmVisits", 509),
        J("<2>Oh, ...I'm sorry|to hear that.", "visita 515 de Jeff"),
        C("<2>Shucks... OK,|never mind.", "visita 529 de Cliff"),
        K("<2>Oh, I'm sorry...|OK, maybe next|time.", "visita 537 de Kai"),
    ],
    "barcos_barco": [
        H("<1>Here's your|bamboo boat.|Write your wish.", "la de las esposas (visitas 185, 261 y 390)"),
        G("<1>This is your|boat. Write your|wish.", "la de las esposas, más seca"),
        J("<1>Here's your|bamboo boat.|Write your wish.", "la de las esposas (visitas 185, 261 y 390)"),
        C("<1>Here's your|boat. Go on,|write your wish.", "la de las esposas, a su manera"),
        K("<1>Here's your|bamboo boat.|Write your wish.", "la de las esposas (visitas 185, 261 y 390)"),
    ],
    "barcos_deseo": [
        H("<1>I wonder where|the boats go. // <2>I hope someone|reads them.", "nuestra, de cartero (Harris 9 y 13)"),
        G("<3>What? My wish?|...I don't talk|about that.", "Gray 48"),
        J("<2>I want the|bakery to|prosper... // <1>But as long as|you're healthy,|that's enough.", "Jeff 20 y Popuri en esa escena (visita 262)"),
        C("<2>I don't like|superstitions|like this. // <1>...What did you|write?", "Fiesta de las Luciérnagas 51 de Cliff"),
        K("<1>I asked for good|grapes! // <3>Oh, was it a|secret?", "nuestra, con sus uvas (Kai 6)"),
    ],
    "luna_invita": [
        H("<1>It's a nice|night. Would you|like to go see // the moon?", "visita 499 y Flores 67 de Harris"),
        G("<1>The moon's out.|Want to go look|at it?", "la de Popuri (visita 264), más seca"),
        J("<1>It's a lovely|moon tonight.|Shall we go see // it from the|mountain?", "la de Popuri (visita 264), a su manera"),
        C("<1>Nice moon|tonight. Let's|go up Moon // Mountain.", "Popuri 264 y Cliff 6"),
        K("<1>The moon is|beautiful! Let's|go see it from // the mountain.", "la de Popuri (visita 264), a su manera"),
    ],
    "luna_mira": [
        H("<1>I always pass|here with the|mail. // <2>It's nice being|able to take my|time looking.", "Fiesta de las Flores 64 de Harris"),
        G("<2>...Not bad.|It's quiet here.", "Fiesta de la Vaca 20 de Gray"),
        juego("jeff", 88),
        juego("sowingFestival", 75),
        K("<1>This moon would|go well with|wine. Next time // I'll bring some.", "nuestra, con su vino"),
    ],
    "luna_bebe": [  # la misma noche, si ya hay bebé (Popuri y Ann también la cambian)
        H("<2>It's beautiful.|Isn't it nice|having family // events|like this?", "Popuri y Ann con bebé en esa escena (visitas 266 y 395)"),
        G("<2>...Not bad.|It's quiet here.", "Fiesta de la Vaca 20 de Gray"),
        J("<1>The dumplings|taste good.|Isn't it nice // having family|events|like this?", "Ann con bebé en esa escena (visita 395)"),
        juego("sowingFestival", 75),
        K("<1>The moon is|really|beautiful. // <3>Isn't it nice|having family // events|like this?", "Ann con bebé en esa escena (visitas 394 y 395)"),
    ],
    "estrellas_invita": [
        H("<1>Would you like|to go watch the|stars with me?", "visita 499 de Harris"),
        G("<1>You can see the|stars well from|the mountain. // ...Want to come?", "Popuri (visita 244), más seca"),
        J("<1>It's the Star|Night Festival.|Shall we watch // the stars from|the mountain?", "la de Popuri (visita 251), a su manera"),
        C("<1>I used to sleep|under the stars.|Want to go see // them from the|mountain?", "nuestra, con su vida de viajero"),
        K("<1>The stars are|out. Let's watch|them from the // mountain!", "la de Popuri (visita 251), a su manera"),
    ],
    "estrellas_mira": [
        H("<2>Wow, a shooting|star! I wish I|could show it to // everybody...", "Fiesta de la Siembra 63 de Harris"),
        G("<2>There. Did you|see it?", "nuestra"),
        J("<3>Oh, a shooting|star! Did you|make a wish?", "Popuri en esa escena (montaña 203)"),
        C("<1>A shooting star. // A wish? ...I've|got all I need.", "Popuri (montaña 203) y Ann 391, a su manera"),
        K("<3>A shooting star!|I hope we can|always be // together.", "Popuri (montaña 203) y María (visita 164)"),
    ],
    "bengalas_invita": [
        H("<1>Tonight is the|Fireworks|Display, right? // Would you like|to watch it with|me?", "María en esa escena (visita 158) y visita 499 de Harris"),
        G("<1>There are|fireworks|tonight. // You can see them|from here. Want|to watch?", "la de las esposas, más seca"),
        J("<1>Shall we watch|the Fireworks|Display from the // farm? It's more|relaxing that|way.", "Popuri en esa escena (visita 245)"),
        C("<1>Hey, there are|fireworks|tonight. // Let's watch from|the farm. It's|quiet here.", "la de las esposas, a su manera"),
        K("<1>The Fireworks|Display is|tonight. // Let's watch it|together from|the farm.", "Ann en esa escena (visita 374)"),
    ],
    "bengalas_si": [
        H("<2>Thank you. I'm|looking forward|to it.", "Popuri en esa escena (visita 246) y Harris 65"),
        G("<2>OK. I'll get|things ready.", "María en esa escena (visita 160)"),
        J("<1>Then I'll make|some tea.", "Jeff 5, con su té"),
        C("<1>All right. I'll|find a good|spot.", "nuestra"),
        K("<1>Yes! I'll get|things ready.", "Karen en esa escena (visita 446)"),
    ],
    "bengalas_mira": [
        juego("flowerFestival", 105),
        G("<1>They're noisy. I|hope the animals|are OK.", "nuestra, con sus animales"),
        J("<1>Isn't it nice to|drink tea and|watch fireworks // this way? I feel|so relaxed.", "Elli mirando la luna (visita 340)"),
        C("<1>This village|really likes|festivals. // ...But this one|is nice.", "Fiesta del Huevo 47 de Cliff"),
        K("<3>Wow, I'm glad we|watched them|together!", "Fiesta de las Flores 109 de Kai"),
    ],
    "bengalas_enciende": [
        H("<1>I bought some|sparklers. Let's|light them.", "María y Popuri en esa escena (visitas 163 y 249)"),
        G("<1>I bought some|sparklers.|...Here.", "la de las esposas, más seca"),
        J("<1>I bought some|sparklers. Shall|we light them?", "la de las esposas, a su manera"),
        C("<1>Hey, I've got|some sparklers.|Want to light // them?", "la de las esposas, a su manera"),
        K("<1>I prepared a|little something|for tonight. // Sparklers!", "Ann en esa escena (visita 378)"),
    ],
    "bengalas_fin": [
        H("<2>I hope we can do|this together|every year.", "María en esa escena (visita 164)"),
        G("<1>...It's over. // I'll clean up.|Go to bed.", "nuestra, seca y práctica"),
        J("<2>Sparklers are|kind of sad. // <1>But I like such|moments.", "Fuegos Artificiales 4 y Jeff 32"),
        C("<1>Cain's scared of|these. // I have to go|look for Cain.", "nuestra, con su halcón (Cliff 68)"),
        K("<3>It feels like|summer has come. // You know, I was|born down south.", "Ann en esa escena (visita 379) y Kai 19"),
    ],
    "luciernagas_casa": [
        H("<1>I always feel|solemn on this|day. // Well, let's go|home.", "Luciérnagas 48 de Harris y Harris 64"),
        G("<1>My mother went|back safely. // ...Let's go|home.", "Luciérnagas 49 de Gray (su madre) y 26 de Popuri"),
        J("<1>The old|traditions calm|the soul. // Well, shall we|go home?", "Luciérnagas 50 de Jeff"),
        C("<1>It's dark. Watch|where you're|going. // Let's go home.", "casa 524 de Cliff"),
        K("<1>I hope my|grandparents are|at peace! // Well, let's go|home.", "Luciérnagas 52 de Kai"),
    ],
}

# Final del juego (escena 1553): tu marido en el papel de la esposa. Todo sale de
# lo que dicen las cinco esposas ahí (Fiesta del Mar y evaluación, 50 a 158).
FINAL = {
    "llama": [
        H("<1>[PLAYER_NAME], we're|just about|ready.", "María ahí (50)"),
        G("<1>......It's|ready.", "María ahí (50), más seca"),
        J("<1>We're just|about ready. The|tea is, too.", "Popuri ahí (107), con su té"),
        C("<1>Hey, we're just|about ready.", "Ann ahí (125)"),
        K("<3>Hey! We're just|about ready.", "Ann ahí (125)"),
    ],
    "padre": [
        H("<1>Father, please|come this way.", "las esposas ahí (67 y 108)"),
        G("<1>......This way,|please.", "las esposas ahí, más seca"),
        J("<1>Father, please|come this way.", "las esposas ahí (67 y 108)"),
        C("<1>Uhmm..... This|way, please.", "las esposas ahí y Cliff 67"),
        K("<1>Father, come|this way,|please.", "Ann ahí (157)"),
    ],
    "faltan": [
        H("<1>Not everyone's|here yet, but|let's get // started. Father,|please come this|way.", "María ahí (154)"),
        G("<1>Some are running|late. // ...This way,|please.", "Elli ahí (156), más seca"),
        J("<1>Well, a few|people are|running late. // Father, please|come this way.", "Elli ahí (156)"),
        C("<1>Not everybody's|here yet, but|...whatever. // This way,|please.", "Ann ahí (157) y Siembra 75 de Cliff"),
        K("<1>Not everybody's|here yet, but|let's start! // Father, come|this way,|please.", "Ann ahí (157)"),
    ],
    "deseo": [
        H("<1>Was it your|grandfather's|wish that you // run the farm?|What were his|last words?", "María ahí (69)"),
        G("<1>What were your|grandfather's|last words?", "las esposas ahí, más seca"),
        J("<1>Was it your|grandfather's|wish for you to // run the farm?|What were his|last words?", "Elli ahí (118)"),
        C("<1>So it was your|grandfather's|wish that you // run the farm?|What were his|last words?", "Ann ahí (127)"),
        K("<2>Was it your|grandfather's|wish that you // run the farm?|What were his|last words?", "Karen ahí (136)"),
    ],
    "palabras": [
        H("<3>You couldn't|make out what he|was saying? // Oh, yes..... the|Potion Shop|Dealer said he // was surprised he|held on until|you came.", "Popuri ahí (110)"),
        G("<1>......You|couldn't make it|out, huh. // They say he held|on until you|came.", "las esposas ahí, más seca"),
        J("<2>..You couldn't|make out what he|was saying? // The Potion Shop|Dealer told me // he held on until|you came.", "Elli ahí (119)"),
        C("<2>...You couldn't|make it out? // I heard he held|on until you|came. // He must have|wanted to see|you.", "Karen ahí (137); el final es nuestro"),
        K("<2>...You couldn't|make out what he|was saying? // I heard he held|on until you|came.....", "Karen ahí (137)"),
    ],
    "averiguaste": [
        H("<1>So did you ever|figure out what|he was trying // to say?", "María ahí (71)"),
        G("<1>......So. Did|you figure it|out?", "Elli ahí (120), más seca"),
        J("<2>I wonder what|your grandfather|wanted to tell // you...? Did you|ever figure it|out?", "Elli ahí (120)"),
        C("<1>Did you figure|out what he|wanted to say?", "Karen ahí (138)"),
        K("<1>I wonder what he|was trying to|say. // Did you ever|figure it out?", "Ann ahí (129)"),
    ],
    "si_bebe": [
        H("<2>Oh... Please|tell [BABY_NAME]|about that when // he grows up.", "María ahí (73)"),
        G("<2>Tell|[BABY_NAME]|about it when he // gets older.", "Ann ahí (130)"),
        J("<1>Oh... Please|tell [BABY_NAME]|about this when // he grows up.", "Elli ahí (121)"),
        C("<1>Tell [BABY_NAME]|about that when|he gets older.", "Ann ahí (130)"),
        K("<3>I'm glad. Tell|[BABY_NAME] when|he gets older.", "Ann ahí (130)"),
    ],
    "si": [
        H("<2>When we have a|child, please|tell him about // this....", "María ahí (74)"),
        G("<2>When we have a|child, tell him|about it.", "Ann ahí (131)"),
        J("<1>When we have a|child, please|tell him about // this....", "Elli ahí (122)"),
        C("<1>When we have a|child, tell him|about this.", "Ann ahí (131)"),
        K("<1>When we have a|child, please|tell him about // this.", "Karen ahí (140)"),
    ],
    "no": [
        H("<2>Oh... you'll|find it...|someday.", "María ahí (75)"),
        G("<1>......You'll|find it.", "María ahí (75), más seca"),
        J("<1>Oh, I think|you'll find it|soon.", "Elli ahí (123)"),
        C("<1>Really... But|you'll figure it|out someday.", "Karen ahí (141)"),
        K("<1>Oh... but you'll|find it soon.|For certain!", "Ann ahí (132)"),
    ],
    "sol": [
        H("<2>I hope tomorrow|is another sunny|day.", "María ahí (76)"),
        G("<2>It won't rain|tomorrow.", "las esposas ahí y Gray 34"),
        J("<1>Let's hope|tomorrow's sunny|too.", "Elli ahí (124)"),
        C("<1>Well, I hope|tomorrow's a|sunny day too.", "Karen ahí (142)"),
        K("<3>I hope we have|sun again|tomorrow!", "Ann ahí (133)"),
    ],
}
# Los hijos. Por número van las frases suyas de cuando tiene uno con su chica; las
# demás son de lo que dicen las esposas del bebé.
HIJOS = {
    # Ella está embarazada: la primera vez que hablas con él.
    "aviso_ella": [
        H("<3>What? The|midwife told you|you're pregnant? // <2>I'm really|looking forward|to it.", "Elli 100 y Harris 65"),
        G("<3>You're|pregnant? Well..|what can I say? // <1>Don't do any|work. I'll do|it.", "Gray 41 y lo que Popuri cuenta de él (Popuri 144)"),
        J("<3>Ummm... Uhhh...|Pregnant? // No, not me. You,|of course. // <2>What can I say?|I'm a bundle of|nerves.", "Jeff 66 y 69"),
        C("<3>You're pregnant?|...A kid... // I don't know|what to do.", "Cliff 56"),
        K("<3>You're pregnant!|My gosh, I'm|already so // nervous!", "Kai 53"),
    ],
    # La mañana en que nace, contigo en la cama a punto de dar a luz (con ella). Es
    # lo primero que se oye: después entra la partera («Until around 3 p.m.!»).
    "dia": [
        H("<3>Oh, uhmmm.....|Are you OK? // <1>I won't go far|away today. // I'll come as|soon as you have|the baby.", "Harris 40 y lo que pide Popuri ahí (casa 251)"),
        G("<1>Calm down. I've|seen a lot of|cows give birth. // I'll look after|the animals.", "su padre, Doug, ahí (casa 380), con sus animales"),
        J("<3>Don't worry. The|birth will go|smoothly. // <1>I'll make some|tea to calm us|down.", "la mujer del alcalde ahí (casa 165), Jeff 71 y su té"),
        C("<3>Hey... The kid|is about to be|born! // <1>I won't go off|today. I'll stay|with you.", "el juego cuando nace un animal (6) y el de los envíos ese día (visita 19)"),
        K("<1>We're having our|baby today! My|gosh... // <2>Calm down, calm|down. It's going|to be OK! // <3>Are you OK?|......I'm fine!", "Kai 53 y su visita 624; Doug ahí (casa 380)"),
    ],
    "nombre": [
        H("<2>Oh, how cute. // Would you give|him a name?", "Harris 46 y Popuri ahí (casa 254)"),
        G("<2>........|<*>(Looks happy) // <1>Give him a name.", "Gray 30 y Ann ahí (casa 382)"),
        J("<3>Cute...Like an|angel. // <1>Please give him|a name.", "Jeff 60 y María ahí (casa 178)"),
        C("<3>So this is our|kid... I can't|believe it. // <1>Give him a name,|[PLAYER_NAME].", "Cliff 56 y 57, Ann ahí (casa 382)"),
        K("<3>Isn't he cute? // <1>Would you give|him a name?", "Kai 56 y Popuri ahí (casa 254)"),
    ],
    "noche": [
        H("<2>It's a wonderful|name. // Thank you...|Good night.", "María ahí (casa 311)"),
        G("<2>...Not bad. // There are three|of us now... // <1>Good night.", "Karen ahí (casa 315)"),
        J("<1>Good name. It's|going to be hard|but we'll try // our best. // Good night.", "Elli ahí (casa 313)"),
        C("<1>That's a good|name. // ...I'm glad I|didn't run. // Good night.", "Elli ahí (casa 313) y Cliff 50"),
        K("<3>That's a good|name. // <1>Now I need to|work even|harder! // Good night.", "visita 625 de Kai y Ann ahí (casa 314)"),
    ],
    # De noche, con el bebé en la cuna.
    "duerme": [
        H("<1>Be quiet. The|baby has finally|fallen asleep.", "María 131"),
        G("<1>The baby's|sleeping. Don't|wake him.", "Ann 123"),
        J("<1>Quiet, the baby|is sleeping now.", "Elli 133"),
        C("<1>The baby just|fell asleep.|Don't wake him // up.", "Karen 122"),
        K("<1>Quiet, please.|The baby just|fell asleep.", "Elli 133 y Karen 122"),
    ],
    # Al enseñárselo en brazos.
    "ensena": [
        H("<2>Oh, how cute. // I wonder if it's|alright to feel|this happy.", "Harris 46 y 62"),
        juego("gray", 30),
        juego("jeff", 60),
        C("<1>Oh, wash your|hands before you|touch him!", "Cliff 58, con «him»"),
        juego("kai", 64),
    ],
    # La noche de la fiebre (sarampión): te despierta, «Call midwife / Call P.
    # shop / We'll manage», y lo que dice si viene alguien o si os apañáis.
    "fiebre": [
        H("<3>[PLAYER_NAME]!|Wake up! It's an|emergency! // [BABY_NAME] has|a high fever.|What should I // do...?", "Elli ahí (casa 351)"),
        G("<1>Wake up. // [BABY_NAME] has|a high fever. // What should we|do?", "Elli ahí (casa 351), más seca"),
        J("<3>[PLAYER_NAME]!|Please wake up! // [BABY_NAME] has|a high fever.|What should I // do...?", "Elli ahí (casa 351)"),
        C("<3>Hey! Wake up! // [BABY_NAME] has|a high fever! // I don't know|what to do...", "Elli ahí (casa 351) y Cliff 56"),
        K("<2>[PLAYER_NAME]!|Wake up! It's an|emergency! // [BABY_NAME] has|a high fever. // What should I|do?", "Elli ahí (casa 351)"),
    ],
    "sarampion": [
        H("<2>Oh...it's the|measles. // I'm glad it|wasn't something|serious.", "Elli ahí (casa 354)"),
        G("<1>The measles?|...Good. It's|not serious.", "Elli ahí (casa 354), más seca"),
        J("<1>Oh...it's the|measles. Pheww. // I'm glad it|wasn't something|serious.", "Elli ahí (casa 354)"),
        C("<1>The measles?|...Phew! What a|relief.", "Elli ahí (casa 354) y casa 280"),
        K("<3>...Phew. It's|the measles. // I'm glad it|wasn't something|serious.", "Kai 76 y Elli ahí (casa 354)"),
    ],
    "cuida": [
        H("<1>Oh, it's just|the measles. // A rash will|appear soon, and|then his // temperature|should go down. // Let's get some|sleep.", "Elli ahí (casa 353)"),
        G("<1>It's the|measles. No|worry. Soon a // rash will appear|and the fever|will break. // You must be|tired. ...Get|some sleep.", "casa 409 y 410 de Gray, cuando viene a ver al hijo de Ann"),
        J("<1>It's OK. It's|just the|measles. // He's going to be|all right, so we|should get some // sleep.", "Elli ahí (casa 353)"),
        C("<1>It's just the|measles. // I don't remember|having it... // He's going to be|all right. Let's|get some sleep.", "Elli ahí (casa 353)"),
        K("<1>It's OK! It's|just the|measles. // He's going to be|all right. Let's|get some sleep.", "Elli ahí (casa 353)"),
    ],
}

# Lo que dice del bebé en casa, por turno: mientras lo esperáis, con menos de 30
# días, cuando gatea (30 a 119) y cuando ya anda.
HIJOS_POR_TURNO = {
    "espera": [
        [H("<1>This is my first|time, so I feel|anxious. Anyway, // I must be|strong.", "Harris 67"),
         H("<1>I'm thinking|about a name for|our baby.", "Popuri 146")],
        [juego("gray", 47),
         G("<1>I should think|about a name. // Let's see.......", "Popuri 116")],
        [juego("jeff", 74),
         J("<2>We're going to|have another|mouth to feed. // <1>I have to work|harder.", "Ann 86 y Jeff 71")],
        [juego("cliff", 55),
         C("<1>When the kid is|bigger, we'll go|up Moon Mountain // together.", "nuestra, con su montaña (Cliff 6)")],
        [juego("kai", 55),
         K("<1>Is it a boy or a|girl? // Either is OK!", "Kai 54, sin Karen")],
    ],
    "chico": [
        [juego("harris", 68), juego("harris", 69)],
        [G("<1>Babies are like|animals. // They can't use|words, but they|understand.", "Ann 107"),
         G("<1>[BABY_NAME]|drinks a lot. // <2>He's healthy.", "Ann 104 y 122")],
        [juego("jeff", 70),
         J("<1>Everyday is a|big fuss. // Everything we do|is for the baby.", "Jeff 76, sin Elli")],
        [juego("cliff", 59), juego("cliff", 60)],
        [K("<3>It's amazing.|All my weariness|leaves when I // look at his|face.", "Kai 58, con «his»"),
         K("<1>I don't think he|looks at things|yet...but he // sure is cute.", "Kai 57, con «he»")],
    ],
    "gatea": [
        [H("<1>The baby's|started to|crawl, so I have // to watch him all|the time.", "María 127"),
         H("<1>I hope he learns|to talk and read|books soon.", "María 130")],
        [G("<1>[BABY_NAME]|laughs a lot. // <2>I wonder what he|sees.", "Popuri 127"),
         G("<1>He's started to|crawl. Watch him|all the time.", "Popuri 131")],
        [J("<3>Look, a tooth is|coming out. It's|so tiny.", "Elli 128"),
         J("<1>Soon maybe he|can eat Elli's|cakes.", "Elli 131 y 132")],
        [juego("cliff", 61),
         C("<1>He's started to|crawl. // ...He won't stay|in one place.|Like me, huh?", "Ann 119, con su vida de viajero")],
        [K("<1>The baby has|started to|crawl. He's // growing so fast!", "Ann 118 y 119"),
         K("<1>The sapling and|the baby are|both growing // fast.", "Kai 55")],
    ],
    "anda": [
        [H("<2>[BABY_NAME] is|quiet when I|read him a book.", "María 128")],
        [G("<1>I wonder if|[BABY_NAME]|likes animals. // ...I hope so.", "Ann 112")],
        [J("<1>Please don't|give him too|many sweets. // Think about the|cavities.", "Karen 119")],
        [C("<1>Our kid can walk|already. // Someday we'll go|on a trip.", "Ann 121, con su vida de viajero")],
        [K("<1>[BABY_NAME] is|pretty spirited. // I hope he grows|up to like|grapes.", "Popuri 126, con sus uvas")],
    ],
}

# La partera, el día que nace, si quien juega es ella (al chico lo echa de casa).
PARTERA = [di("Midwife", "<1>It's going to|take some time. // Until around|3 p.m.!", "la partera ahí (casa 164)")]
# La adopción: el chico con uno de los cinco o Claire con una de las chicas. La Diosa
# viene por su cuenta, con el bebé en brazos; se despide con la suya de siempre
# (montaña 251). «Adopt» no sale nunca en el juego, así que lo cuenta con sus palabras.
DIOSA = [
    di("Harvest_Goddess", "<1>Hello. How are|you?♡ // Today I came to|see you. // You two really|love each other,|don't you? // <2>I'm jealous.", "la Diosa (montaña 205, 208 y 209)"),
    di("Harvest_Goddess", "<1>This baby has no|family. // You two would be|perfect for him. // Please take good|care of him.", "nuestra; el final, de Doug (casa 384) y Sasha (casa 455)"),
    di("Harvest_Goddess", "<1>Thank you♡ // Oh, he cries a|lot at night.|Hee hee.", "la Diosa (montaña 208) y Elli 120"),
]
CHICAS = ["Maria", "Popuri", "Elli", "Ann", "Karen"]
# Lo que contesta cada uno cuando ella os lo ofrece: los cinco y las cinco.
ADOPTA = [
    H("<3>Oh, uhmmm..... // I've never held|a baby before... // <2>Thank you very|much. I'll do my|best.", "Harris 1, 38 y 40, y Cliff 55"),
    G("<1>What the..? // <3>...... // <2>I'm not saying|it's bad. // <1>OK. I'll try.", "Gray 29, 35, 56 y 57"),
    J("<2>Oh, my|goodness.... // Hmmm, papa? No,|father.... Daddy|is OK, too... // <1>Oh, sorry. Yes,|of course.", "Jeff 74 y 85"),
    C("<3>...A kid? I've|never had any|contact with // babies. // <1>Well, I hatched|Cain from an|egg. // Maybe it's not|so different.", "Cliff 55, 56, 69 y 74"),
    K("<3>My gosh, I'm|already so|nervous! // <1>Can I hold him? // I'll plant a new|sapling|tomorrow!", "Kai 53 y 55"),
    di("Maria", "<2>I...uhhh... // I haven't read|any books about|babies yet... // <8>...Thank you|very much.", "María 60, 93 y 102"),
    di("Popuri", "<2>I'm so happy♡|.... Thank you. // <6>I guess I can't|take naps|anymore. // <1>Well, that's OK.", "Popuri 69 y 101"),
    di("Elli", "<7>Oh, how sweet. // <2>Hee, hee♡ I want|everybody to|know. // <1>I wonder if he's|hungry.", "Elli 73, 100 y 119"),
    di("Ann", "<5>What!? I only|know how to cook|three things! // <3>...He just|drinks milk? // <2>Then leave it to|me!", "Ann 79 y Doug ahí (casa 380), su padre"),
    di("Karen", "<2>Huh? Are you|serious...? // <9>I hope he won't|cry all night. // <8>...Well, he is|cute. OK.", "Karen 57, 103 y 116"),
]
# Ya con él en brazos, y la noche: las de los cinco están en HIJOS.
ELLAS_NOMBRE = [
    di("Maria", "<6>Oh, how sweet. // <1>Honey...please|give him a name.", "María 69 y ahí (casa 178)"),
    di("Popuri", "<1>Ha ha, cute. // Would you give|him a name?", "Popuri 75 y ahí (casa 254)"),
    di("Elli", "<2>He's so tiny♡ // <1>Honey, please|name our baby...", "Elli 128 y ahí (casa 330)"),
    di("Ann", "<3>Is it OK to hold|him like this? // <2>Give him a name.", "Ann ahí (casa 382)"),
    di("Karen", "<2>He's staring at|me. // <9>.....Please|...give him...a|name.", "Karen ahí (casa 453) y Ann 115"),
]
ELLAS_NOCHE = [
    juego("houseCutscenes", 311),
    di("Popuri", "<2>Thank you♡ // <6>I feel sleepy.|...Good...|night...", "Popuri ahí (casa 312), sin el parto"),
    juego("houseCutscenes", 313),
    di("Ann", "<2>Yes! Good! // <7>...Yawwwwwnnnn,|I feel so tired. // ...Good...night.", "Ann ahí (casa 314), sin el parto"),
    di("Karen", "<1>Not bad...heh?|There are three|of us now... // <8>Work hard, dear♡ // [CHARACTER_AVATAR:KAREN_10]...I'm going to|get some sleep|now...... // Goodnight......", "Karen ahí (casa 315), con «dear» (Karen 66) en vez de «daddy»"),
]
# Lo que dicen después del parto, de dar el pecho o de a quién sale: con un bebé
# adoptado, otra cosa. Van con el banco y el número de la original.
ADOPTADO = [
    ("maria", 120, di("Maria", "<6>I think|[BABY_NAME] likes|you.", "María 120, sin el parecido")),
    ("maria", 121, di("Maria", "<1>I'm so busy with|the baby. It's|sad I can't read // books.", "María 121, sin el parto")),
    ("ann", 100, di("Ann", "<3>I can't ride|with the baby.|How boring! // If I don't|exercise enough|my body'll fall // apart.", "Ann 98 y 100, sin el parto")),
    ("ann", 110, di("Ann", "<2>Don't you think|[BABY_NAME]|laughs like you?", "Ann 110, sin el parecido")),
    ("ann", 120, di("Ann", "<3>Ouch, the baby|bit me!", "Ann 120, sin dar el pecho")),
    ("karen", 102, di("Karen", "<1>I can't dance|with the baby|here. // My body'll fall|apart.", "Karen 102, sin el parto")),
    ("harris", 46, H("<2>Oh, how cute.", "Harris 46, sin el parecido")),
    ("popuri", 76, di("Popuri", "<1>Sweet♡", "Popuri 76, sin el parecido")),
    ("sasha", 44, di("Sasha", "<1>The baby likes|Karen, doesn't|he?", "Sasha 44, sin el parecido")),
    ("shipper", 21, di("Shipper", "<1>He looks|healthy.", "el repartidor 21, sin el parecido")),
    ("houseCutscenes", 350, di("Elli", "<2>Today is|[BABY_NAME]'s|birthday♡ The // cake is ready,|so let's eat.", "casa 350, sin el parto")),
    ("houseCutscenes", 405, di("Ann", "<1>Today is|[BABY_NAME]'s|birthday. I // bought a cake,|so let's|celebrate.", "casa 405, sin el parto")),
    ("houseCutscenes", 473, di("Karen", "<8>Today is|[BABY_NAME]'s|birthday! Let's // celebrate.", "casa 473, sin el parto")),
]
# Tu hijo dice «Ma ma» para llamar a tu mujer: con marido, «Pa pa». (A la
# granjera la llama «Ma ma» en las demás; eso lo cambia su mod.)
PAPA = [juego("baby", 14)]
# Vecinos que dicen «your wife»: la misma frase, con su nombre.
VECINOS = [
    di("Duke", "<1>Hey, don't you|have to go home|early tonight? // [WIFE_NAME] will|get angry.", "Duke 19"),
    di("Ellen", "<1>[PLAYER_NAME].|Get along with|[WIFE_NAME]. // You'll be|together a long|time.", "Ellen 31"),
    di("Midwife", "<1>Do you interact|with your child? // Don't leave it|all up to|[WIFE_NAME] just // because you're|busy.", "la partera 36"),
    di("Shipper", "<1>[WIFE_NAME] is a|good man. // Take good care|of him.", "el repartidor 31"),
    di("Shipper", "<1>Hey, hey, don't|go off today.|Stay home. // I'll take care|of the shipping.", "el repartidor ese día (visita 19)"),
]

# Fiesta de las Flores: el alcalde, si eres quien tiene que bailar con la diosa y
# le dices que no. En el juego dice «choose another girl»; con pareja entre los
# rivales, no.
ALCALDE = [di("Mayor", "<2>Oh, no?.. Well|then, choose|your partner.", "el alcalde ahí (5 y 6)")]

# Fiesta de la Cosecha: Jeff, casado, te pregunta si ha engordado (16) y le dices
# que sí. En el juego dice que Elli se enfada si deja algo en el plato (18).
COSECHA_JEFF = [J("<2>I thought so. // <4>What do I do|with this cake? // I have to eat|the whole thing?|Oh, brother.", "Jeff ahí (18) y Jeff 86")]

# Fiesta de las Flores, si la diosa es Claire (Farm Girl 1.0.5): tu novio o marido
# dice lo que en el juego le dice a su mujer cuando la diosa es ella (105 a 109).
# La de Jeff habla del padre de Elli: aquí, de tu abuelo.
DIOSA_FLORES = [juego("flowerFestival", 105), juego("flowerFestival", 106),
                J("<1>I wish your|grandpa could|have seen this.", "Jeff ahí (107), con tu abuelo"),
                juego("flowerFestival", 108), juego("flowerFestival", 109)]

# Lo que te contesta si lo sacas a bailar: su frase de siempre (la pone
# baile_rivales.py; aquí solo para la hoja de repaso).
BAILE = {"Harris": 68, "Gray": 75, "Jeff": 80, "Cliff": 86, "Kai": 92}

# Quién habla en los grupos que no van uno por rival.
# Los sucesos de corazón (herramientas/eventos_corazon.py): cinco por cada uno, como
# los de las chicas. Cada escena pide su texto por su nombre. Lo que ya dice en HM64
# va con su número; los planes salen de sus temas del juego y, en Gray, Cliff y Kai,
# de sus escenas en Harvest Moon Girl (el paseo, la foto, las estrellas, el mar), con
# palabras de HM64. Las preguntas y los menús van aparte: los abre el juego.
CORAZON = {
    "Harris": {
        # 1. Te trae a la granja el plato de su abuela.
        "regalo_hola": juego("harris", 72),
        "regalo_da": H("<3>Oh, uhmmm..... // <1>This is the dish|my grandma often|cooked. I made // too much, so|this is for you.", "Harris 40 y 42"),
        "regalo_come": juego("harvestFestival", 11),
        "regalo_adios": H("<1>I still have|mail to deliver.|See you later.", "Harris 33 y 78"),
        # 2. Su domingo en la biblioteca.
        "propio_hola": juego("harris", 25),
        "propio_libro": juego("harris", 26),
        "propio_cartero": H("<2>It says here|this village had|a mailman a long // time ago. // And there was no|road at all!", "nuestra, con su libro de historia (Harris 26) y su trabajo"),
        "propio_tarde": H("<3>Oh...is it this|late already? // I, I don't know|what I read...", "nuestra; se despista contigo delante (Harris 40)"),
        "propio_adios": H("<2>I'm glad I took|it easy today. // <1>It's getting|dark. Take care.", "Harris 23, 24 y 35"),
        # 3. La carta que se le cae en el camino.
        "confianza_es_mia": juego("harris", 47),
        "confianza_no": H("<1>I see.... // <2>Thank you for|picking it up,|[PLAYER_NAME].", "Harris 38"),
        "confianza_para_mi": H("<3>H—h—how did you|know that!? // No, I mean...|It doesn't have|an address yet.", "Harris 25 y mercado 21"),
        "confianza_reescribe": juego("harris", 48),
        "confianza_adios": H("<3>Well, I, I'll be|going back to|work.", "mercado 36"),
        # 4. La vista desde la montaña.
        "salida_si": H("<2>Oh, good! It's|not far.", "nuestra"),
        "salida_no": juego("farmVisits", 503),
        "salida_vista": juego("sowingFestival", 63),
        "salida_luces": H("<1>Do you see all|those lights? // I go to every|one of them with|the mail.", "nuestra, de cartero (Harris 12)"),
        "salida_piernas": H("<2>When I go to|your farm, my|legs feel so // light, like I'm|floating.", "Harris 80"),
        "salida_apuro": H("<3>Oh, uhmmm..... // I mean...the|road there is|very good.", "nuestra; se apura y cambia de tema (Harris 40)"),
        "salida_adios": H("<1>It's cold up|here. Let's go|home.", "Harris 31 y 64"),
        # 5. La carta en mano.
        "declara_hola": H("<1>Good morning.|There's a letter|for you today. // <3>...It doesn't|have an address.|I brought it // myself.", "Harris 13 y mercado 21"),
        "declara_dice": H("<3>I gave it a lot|of thought... // I like you,|[PLAYER_NAME].", "Harris 53"),
        "declara_mas": H("<2>At first I was|happy just to|see you. // But I'm greedy.|I want to talk|with you more // and more...", "Harris 51"),
        "declara_si": H("<3>Oh...really!? // <2>I'm so happy... // If some day you|give me a blue|feather... // I'll take better|care of it than|of any letter.", "Elli ahí (pueblo 60), con su trabajo"),
        "declara_no": H("<3>I...I see. // <1>Thank you for|telling me. // I'll bring your|mail tomorrow,|like always.", "Harris 38 y 78"),
        "declara_adios": H("<3>I, I'll be going|back to work!", "mercado 36"),
    },
    "Gray": {
        "regalo_hola": juego("gray", 31),
        "regalo_da": G("<1>...I made too|many. Eat before|it gets cold.", "Gray 33 y 65"),
        "regalo_come": juego("gray", 30),
        "regalo_adios": juego("gray", 2),
        # 2. Con tu perro.
        "propio_perro": juego("gray", 44),
        "propio_hola": juego("harvestFestival", 12),
        "propio_listo": juego("gray", 23),
        "propio_bien": G("<1>...It comes when|you call. // <2>You take good|care of it. Not|bad.", "Gray 19 y Fiesta de la Vaca 20"),
        "propio_adios": juego("gray", 26),
        # 3. La oveja que no come.
        "confianza_no_come": G("<1>......It won't|eat. Not since|yesterday.", "nuestra, con sus animales"),
        "confianza_queda": G("<3>......Do what|you want.", "nuestra, a su manera (Gray 12)"),
        "confianza_ya": G("<2>......It ate.", "nuestra"),
        "confianza_gracias": G("<1>You didn't say|a word. // Animals like|that. // <3>......Me too.", "Gray 52, y lo que piensa de hablar (Gray 48)"),
        "confianza_va": G("<1>......Right. You|have your own|animals. // Take care of|them.", "Gray 32"),
        "confianza_adios": juego("gray", 39),
        # 4. Las flores del rancho.
        "salida_si": juego("sowingFestival", 66),
        "salida_no": juego("farmVisits", 509),
        "salida_flores": G("<1>My mother liked|these flowers. // I buy the seeds|every spring. // ...Is it|strange?", "tienda 18, Fiesta de las Flores 71 y Fiesta de los Espíritus 49"),
        "salida_callado": G("<1>I'm a poor|talker. // <2>...That's OK|with you. Good.", "Gray 52"),
        "salida_adios": G("<1>......It's late.|Let's go.", "nuestra"),
        # 5. Lo dice.
        "declara_nada": juego("gray", 12),
        "declara_mentira": G("<1>......No. That's|a lie.", "nuestra, sobre Gray 12"),
        "declara_dice": G("<3>......I like|you. // <1>As much as the|animals.", "nuestra, con lo que más quiere"),
        "declara_si": G("<3>.......... // <1>Is that so. // Then bring me a|blue feather. // ...Some day.|When you want.", "Karen ahí (playa 37), a su manera"),
        "declara_no": juego("farmVisits", 509),
        "declara_adios": G("<1>That's all. // ...Hurry up and|get back to|work.", "Gray 39"),
    },
    "Jeff": {
        "regalo_hola": juego("jeff", 3),
        "regalo_da": J("<1>When you're|tired, sweets|are good. // I brought you|some cake.", "Jeff 5"),
        "regalo_come": J("<1>Isn't it good? // <2>I've been|whipping cream|all morning. I // can't raise my|hand.", "Jeff 6 y 87"),
        "regalo_adios": juego("farmVisits", 631),
        # 2. La lección de té.
        "propio_hola": J("<1>Welcome. // <2>You're the first|customer today. // <1>I have time, so|I'll teach you|how to make tea.", "Jeff 2, 20 y 22"),
        "propio_secreto": juego("jeff", 15),
        "propio_prueba": J("<1>Now you try. Use|the magic|formula.", "Jeff 17"),
        "propio_dulce": juego("jeff", 50),
        "propio_mejor": J("<3>It's better than|mine! // <2>...Please don't|tell anybody.", "Jeff 23"),
        # 3. Pescando el lunes.
        "confianza_hola": juego("jeff", 34),
        "confianza_pica": J("<3>Huh! A fish!|What should I|do!?", "Jeff 58 y 85"),
        "confianza_escapa": J("<1>What can I say?|It got away.", "Jeff 47"),
        "confianza_te": juego("jeff", 36),
        "confianza_no": J("<2>Is that so? // <1>Well, that's|what the fish|said, too.", "Jeff 51"),
        # 4. De noche en el bar.
        "salida_si": J("<1>Good. Let's go.", "farmVisits 514"),
        "salida_no": J("<2>Is that so?|Maybe next time,|then.", "Jeff 51 y tienda 20"),
        "salida_bar": juego("jeff", 41),
        "salida_puerta": J("<2>Lately I look at|the door every|time it opens. // <1>...It's usually|the Mayor.", "nuestra, con su panadería vacía (Jeff 20)"),
        "salida_noche": juego("jeff", 88),
        # 5. Se da cuenta.
        "declara_hola": J("<2>[PLAYER_NAME]...|What can I say?|I'm not good at // this kind of|thing.", "Jeff 47 y mercado 38"),
        "declara_dice": J("<3>I suddenly|realized... // <1>I like you,|[PLAYER_NAME].", "Jeff 46"),
        "declara_mas": J("<1>I would have|regretted not|telling you.", "Jeff 65"),
        "declara_si": J("<3>Really!? With|me? // <1>Then I'll wait|for your blue|feather. // <2>...Not too long,|I hope.", "Elli ahí (pueblo 60)"),
        "declara_no": J("<2>Is that so? // <1>What can I say?|Please come for|tea anyway.", "Jeff 51, 47 y 36"),
        "declara_adios": J("<3>Oh, my goodness.|I left the|bakery open!", "Jeff 85"),
    },
    "Cliff": {
        "regalo_hola": C("<1>Hi, [PLAYER_NAME].|What's up?", "Cliff 43, que lleva dentro el nombre de una de tus vacas"),
        "regalo_da": juego("cliff", 37),
        "regalo_come": C("<1>You drank it|all? Even Cain|can't stand it.", "nuestra, con Cain"),
        "regalo_adios": juego("cliff", 28),
        # 2. Cain.
        "propio_huevo": juego("cliff", 69),
        "propio_amigo": juego("cliff", 70),
        "propio_brazo": C("<1>Hold out your|hand. Stay|still.", "nuestra"),
        "propio_gusta": juego("cliff", 68),
        "propio_adios": C("<2>...That's a|first. // <1>See you.", "Cliff 1"),
        # 3. La foto que se le cae.
        "confianza_mia": C("<2>...Hey. That's|mine.", "nuestra"),
        "confianza_quien": C("<1>My family. It's|the only picture|I have.", "Harvest Moon Girl, la foto de su familia"),
        "confianza_toma": juego("cliff", 31),
        "confianza_perder": juego("cliff", 66),
        "confianza_adios": C("<1>...So, thanks. // Cain, you should|have told me.", "nuestra, con su ironía"),
        # 4. Las estrellas.
        "salida_si": C("<1>Good. Cain knows|the way.", "nuestra, con Cain"),
        "salida_no": C("<1>Shucks. Well,|the stars won't|run away.", "farmVisits 529"),
        "salida_sitios": juego("cliff", 65),
        "salida_estrellas": C("<1>The stars are|the same|everywhere. // <2>But tonight they|look better...", "nuestra, con sus viajes (Cliff 65)"),
        "salida_compania": C("<1>Maybe it's who|I'm with. // ......I mean|Cain.", "nuestra, con su ironía"),
        "salida_adios": C("<1>It's late. Let's|go back.", "nuestra"),
        # 5. No se va.
        "declara_sur": C("<2>This morning I|was heading|south. // I walked as far|as the road. // <1>...Then I came|back.", "Cliff 30"),
        "declara_palabras": C("<2>I don't trust|words, so I'll|only say this // once.", "Cliff 13"),
        "declara_dice": C("<3>I like you.", "nuestra"),
        "declara_si": C("<3>......Really? // <1>If so, prove it.|With a blue|feather. // And not one of|Cain's.", "Ann ahí (rancho 54 y 55), con Cain"),
        "declara_no": C("<2>...Sorry. I kind|of figured that. // <1>But we can stay|friends, right?", "Ann ahí (rancho 52 y 53)"),
        "declara_adios": C("<1>Ha, ha. Don't|make that face.|See you again.", "Cliff 28 y 43"),
    },
    "Kai": {
        "regalo_hola": juego("kai", 4),
        "regalo_da": K("<1>Look! Oranges|from back home! // My brothers sent|me a lot. Try|one!", "Kai 11 y 13"),
        "regalo_come": K("<3>Isn't it sweet?|It's the sun|down south!", "Kai 10 y 20"),
        "regalo_adios": juego("farmVisits", 539),
        # 2. La tierra de las viñas.
        "propio_tierra": juego("kai", 7),
        "propio_ayuda": K("<1>Do you want to|help? Let's do|our best!", "Kai 71"),
        "propio_caer": juego("kai", 2),
        "propio_cara": K("<3>Ha ha ha! You|have soil on|your face! // <1>...Me too?|Where?", "Kai 41"),
        "propio_adios": juego("kai", 63),
        # 3. Su barrica.
        "confianza_hola": juego("kai", 47),
        "confianza_barrica": K("<2>...This one is|mine. I made it|from my own // grapes. The|Master doesn't|know.", "Kai 49 y 29"),
        "confianza_dilo": juego("kai", 31),
        "confianza_prueba": K("<1>You'd be the|first to drink|it!", "nuestra"),
        "confianza_rico": K("<3>It's good!?|Really!? // <1>OK! I'll tell|the Master|tomorrow!", "Kai 31"),
        "confianza_adios": juego("kai", 66),
        # 4. El mar de noche.
        "salida_si": K("<3>Great! Let's|go!", "nuestra"),
        "salida_no": K("<2>Oh, I'm sorry... // <1>Next time, then!", "farmVisits 537"),
        "salida_mar": juego("kai", 80),
        "salida_casa": K("<2>My hometown is|across that|ocean. // I haven't gone|back in five|years.", "Kai 10 y 80"),
        "salida_ensenar": K("<3>I want to show|it to you! // <1>The oranges, the|sea... // And all my noisy|brothers!", "Kai 11 y 13; Harvest Moon Girl, su isla"),
        "salida_adios": K("<1>It's late! Let's|go back!", "nuestra"),
        # 5. A gritos.
        "declara_espera": K("<1>Oh, hi|[PLAYER_NAME]. // <2>I was waiting|for you.", "Kai 47 y 79"),
        "declara_valor": K("<2>I haven't had|the guts to say|this. It's // shameful!", "Kai 29 y 30"),
        "declara_dice": K("<3>I like you,|[PLAYER_NAME]!!", "nuestra, a gritos"),
        "declara_mas": K("<1>I said it! // <2>...Do you think|the whole|village heard?", "nuestra"),
        "declara_si": K("<3>Really!? Do you|promise!? // <1>Then I'll wait|for a blue|feather! // I'll work twice|as hard until|then!", "Popuri ahí (monte 194) y farmVisits 625"),
        "declara_no": K("<2>Oh......I see. // <1>But I'm glad I|said it! // Let's both do|our best!", "Kai 71"),
        "declara_adios": juego("farmVisits", 633),
    },
}
# Lo que te preguntan y, en la tercera, qué puedes contestar (en la cuarta, el
# «OK / I'm busy» del juego).
CORAZON_CONFIANZA = [
    H("<3>[PLAYER_NAME]...|did you read it?", "nuestra"),
    juego("gray", 13),
    J("<1>I made tea for|two, just in|case. Will you // join me?", "Jeff 36"),
    C("<2>.......... // You're not going|to ask?", "Cliff 31"),
    K("<2>What should I|do? If it's no|good, he'll // shout at me...", "Kai 28"),
]
CORAZON_MENU = [("mod", t, "las respuestas") for t in ("No\nIs it for me?", "I’ll stay\nI’ll go home", "OK\nI’m busy", "Who are they?\nHere you are", "Tell him\nLet me try it")]
# Al declararse: lo que preguntan ellas y sus mismas respuestas.
CORAZON_DECLARA = [
    H("<3>Uhmmm...... // I want to know|about your|feelings.", "Elli ahí (pueblo 58)"),
    G("<1>...... // What about you?", "nuestra"),
    J("<2>Umm...do you|like me?", "Karen ahí (playa 35)"),
    C("<1>...Does saying|that muddle|things?", "Ann ahí (rancho 50)"),
    K("<2>Do you like me,|[PLAYER_NAME]!?", "Karen ahí (playa 35)"),
]
CORAZON_DECLARA_MENU = [("mod", t, o) for t, o in (("I like you.\nSomeone else.", "pueblo 59"), ("I like you.\nSomeone else.", "pueblo 59"), ("Yes.\nNo.", "playa 36"),
                                                  ("Muddled\nReally happy", "rancho 51"), ("Yes.\nNo.", "playa 36"))]
CORAZON_SALIDA = [
    H("<1>Good evening. My|work is done for|today. // <3>Uhmm...there's a|place I want to|show you. // Do you have the|time?", "Harris 56 y 64"),
    juego("farmVisits", 506),
    juego("jeff", 25),
    C("<1>Hey. The sky is|clear tonight. // Do you want to|go see the|stars?", "nuestra; en Harvest Moon Girl te invita a salir de noche"),
    K("<1>[PLAYER_NAME]!|Let's go to the|beach tonight!", "Kai 80; en Harvest Moon Girl, su paseo por la playa"),
]
# Si caes enfermo y ninguna chica te aprecia más: la visita que hacen ellas (casa 158 y 160).
CORAZON_ENFERMO = [
    H("<3>S—sorry for|intruding. But|there was no // answer... // <1>This is soup|and this is|medicine.", "María ahí (casa 158)"),
    G("<1>......Don't|move. // When animals are|sick, they rest. // You too. Eat.", "María ahí (casa 158) y Gray 19"),
    J("<2>Oh, you're|awake. You need|to rest. // <1>This is ginger|soup. My grandma|taught me.", "Elli ahí (casa 308) y Jeff 7"),
    C("<1>Hi. There was no|answer so I just|came in. // This is hunters'|soup. Don't ask|what's in it.", "Ann ahí (casa 374) y Cliff 37"),
    K("<2>[PLAYER_NAME]!|Are you OK!? // <1>I brought soup!|And medicine!", "tienda 51"),
]
CORAZON_ENFERMO_ADIOS = [
    H("<1>Please get lots|of rest today. // Take care of|yourself.", "María ahí (casa 160) y Harris 35"),
    G("<1>...Get some|sleep.", "Gray de médico (64:410)"),
    J("<1>Good night. When|you're better,|come and have // some tea.", "Jeff 77 y 0"),
    C("<1>Cain says get|well. // ......OK, I said|it.", "nuestra, con su ironía"),
    K("<2>...Did I shout?|Sorry! // <1>Get well soon!", "nuestra"),
]

QUIEN = {"txt_baile_alcalde": ["Mayor"], "txt_cosecha_jeff": ["Jeff"], "txt_hijo_partera": ["Midwife"], "txt_hijo_diosa": ["Harvest_Goddess"] * 3,
         "txt_hijo_adopta": RIVALES + CHICAS, "txt_hijo_ellas_nombre": CHICAS, "txt_hijo_ellas_noche": CHICAS,
         "txt_hijo_adoptado": [re.sub(r".*AVATAR:([A-Z]+)_.*", lambda m: m[1].capitalize(), a[2][1], flags=re.S) for a in ADOPTADO], "txt_hijo_papa": ["Baby"],
         "txt_cena_menu": [""], "txt_vecinos": ["Duke", "Ellen", "Midwife", "Shipper", "Shipper"]}

# Aquí «he/his/him» es el abuelo, el bebé (en el juego siempre es niño) o tu
# marido, y «she», la Diosa; nunca quien juega.
HABLAN_DE_OTRO = {"txt_final_" + n for n in ("deseo", "palabras", "averiguaste", "si_bebe", "si")} | {"txt_vecinos", "txt_cena_menu", "txt_menu_tobillo", "txt_sueno"}
# Hablan de un perro, de Cain, del dueño de las viñas o de quien te mira en el banco.
DE_OTRO = {"Good boy.", "Don’t call Ann. ......She’ll laugh.", "I hatched Cain from an egg. ...So, he thinks I’m his father.", "Tell him Let me try it",
           "What should I do? If it’s no good, he’ll shout at me..."}
DE_HIJOS = re.compile(r"txt_hijos?_")
# Y ahí siguen prohibidas las que solo pueden ser de quien juega.
GENERO_HIJOS = re.compile(r"\b(wife|husband|guys?|lady|m[ae]n|wom[ae]n|bride|groom|sweetheart|mom(my)?|mothers?|dad)\b", re.I)

ANCHO = 16
FILAS = 3
GENERO = re.compile(r"\b(wife|husband|guys?|lady|girls?|boys?|m[ae]n|wom[ae]n|he|she|him|her|his|bride|groom|sweetheart)\b", re.I)
BUFER = 0x400
LARGO_VARIABLE = 6
RE_CODIGO = re.compile(r"\[([A-Z_]+)(?::[A-Z0-9_]+)?\]")
VARIABLES = {"PLAYER_NAME", "BABY_NAME", "WIFE_NAME", "DATE_NUMBER", "CURRENT_SEASON_NAME"}
# El juego nunca escribe estas; las demás palabras tienen que salir en él.
PERMITIDAS = {"sunday", "moon’s", "boats"}  # «Sundays», «the moon», «boat»
PROHIBIDAS = re.compile(r"\b(okay|hehe|yeah right|gonna)\b", re.I)


def ancho(linea):
    return len(RE_CODIGO.sub(lambda m: "X" * LARGO_VARIABLE if m.group(1) in VARIABLES else "", linea).rstrip(" "))


def limpio(texto):
    return re.sub(r"\s+", " ", RE_CODIGO.sub(" ", texto)).strip()


def con_genero(nombre, texto):
    if nombre in HABLAN_DE_OTRO or limpio(texto) in DE_OTRO:
        return False
    return (GENERO_HIJOS if DE_HIJOS.match(nombre) else GENERO).search(limpio(texto))


def comprobar(nombre, texto, filas, palabras):
    errores = []
    if con_genero(nombre.split("[")[0], texto):
        errores.append(f"{nombre}: palabra con género: {texto!r}")
    if PROHIBIDAS.search(texto):
        errores.append(f"{nombre}: palabra que el juego no usa: {texto!r}")
    raras = [w for w in re.findall(r"[a-z]+(?:’[a-z]+)?", limpio(texto).lower()) if w not in palabras and w not in PERMITIDAS]
    if raras:
        errores.append(f"{nombre}: no salen en el juego: {raras}")
    bloque = 0
    for linea in texto.split("\n"):
        if ancho(linea) > ANCHO:
            errores.append(f"{nombre}: línea de {ancho(linea)} letras: «{linea}»")
        bloque += 1
        if bloque > filas:
            errores.append(f"{nombre}: más de {filas} líneas sin espera")
        if W in linea:
            bloque = 0
    return errores


def macro(banco):
    return re.sub(r"(?<=[a-z])(?=[A-Z])", "_", banco).upper() + "_TEXT_INDEX"


def main():
    decomp, baserom = Path(sys.argv[1]), Path(sys.argv[2])
    sys.path.insert(0, str(decomp / "tools"))
    if "numpy" not in sys.modules:
        sys.modules["numpy"] = types.SimpleNamespace(ndarray=object)
    from libhm64.common import rom
    from libhm64.text import addresses, extractor, transpiler
    rom.set_rom_path(baserom)
    cod = transpiler.TextEncoder(modding=False)
    dec = [v for v in vars(extractor).values() if isinstance(v, type) and hasattr(v, "decode_and_format")][0]()
    macros = set(re.findall(r"#define (\w+_TEXT_INDEX) ", (decomp / "src/assetIndices/texts.h").read_text(encoding="utf-8")))

    def del_juego(banco, n):
        b = addresses.get_text_bank_by_name(banco)
        a, z = (rom.read_u32_be(b.index_start + 4 * (n + i)) for i in (0, 1))
        return re.split(r"\[TEXTEND\]|\[BLOCK_END:", dec.decode_and_format(rom.read_bytes(b.text_start + a, b.text_start + z)))[0]

    palabras = set()
    for b in addresses.get_all_text_banks():
        if b.name == "recipesJapanese":
            continue
        for n in range((b.index_end - b.index_start) // 4 - 1):
            try:
                palabras |= set(re.findall(r"[a-z]+(?:’[a-z]+)?", limpio(del_juego(b.name, n)).lower()))
            except Exception:
                pass

    grupos = [("txt_acepta", ACEPTA, FILAS), ("txt_rechaza", RECHAZA, FILAS), ("txt_prometido", PROMETIDO, FILAS), ("txt_boda", BODA, 5)]
    por_turno = {"casado": CASADO, **{f"hijos_{n}": t for n, t in HIJOS_POR_TURNO.items()}}
    grupos += [(f"txt_{n}_{RIVALES[r].lower()}", t[r], FILAS) for n, t in por_turno.items() for r in range(5)]
    grupos += [(f"txt_noche_{n}", t, FILAS) for n, t in NOCHES.items()]
    grupos += [(f"txt_cena_{n}", t, FILAS) for n, t in CENA.items()] + [("txt_cena_menu", CENA_MENU, 4), ("txt_diosa_flores", DIOSA_FLORES, FILAS)]
    grupos += [(f"txt_final_{n}", t, FILAS) for n, t in FINAL.items()]
    grupos += [("txt_baile_alcalde", ALCALDE, FILAS), ("txt_cosecha_jeff", COSECHA_JEFF, FILAS), ("txt_hijo_partera", PARTERA, FILAS), ("txt_hijo_diosa", DIOSA, FILAS), ("txt_hijo_papa", PAPA, FILAS), ("txt_vecinos", VECINOS, FILAS)]
    grupos += [(f"txt_hijo_{n}", t, FILAS) for n, t in HIJOS.items()]
    grupos += [("txt_hijo_adopta", ADOPTA, FILAS), ("txt_hijo_ellas_nombre", ELLAS_NOMBRE, FILAS), ("txt_hijo_ellas_noche", ELLAS_NOCHE, FILAS),
               ("txt_hijo_adoptado", [a[2] for a in ADOPTADO], FILAS)]

    grupos += [(f"txt_corazon_{r.lower()}", list(CORAZON[r].values()), FILAS) for r in RIVALES]
    grupos += [("txt_corazon_confianza", CORAZON_CONFIANZA, FILAS), ("txt_corazon_menu", CORAZON_MENU, 2), ("txt_corazon_salida", CORAZON_SALIDA, FILAS),
               ("txt_corazon_declara", CORAZON_DECLARA, FILAS), ("txt_corazon_declara_menu", CORAZON_DECLARA_MENU, 2),
               ("txt_corazon_enfermo", CORAZON_ENFERMO, FILAS), ("txt_corazon_enfermo_adios", CORAZON_ENFERMO_ADIOS, FILAS)]

    grupos += [(f"txt_fechas_{r.lower()}", list(FECHAS[r].values()), FILAS) for r in RIVALES]
    grupos += [(f"txt_pide_{n}", t, FILAS) for n, t in PREGUNTAS.items()]
    grupos += [("txt_menu_tobillo", [MENU_TOBILLO], 2), ("txt_menu_malo", [MENU_MALO], 2), ("txt_menu_vuelve", [MENU_VUELVE], 2), ("txt_sueno", SUENOS, FILAS),
               ("txt_cuida", CUIDA, FILAS), ("txt_cuida_adios", CUIDA_ADIOS, FILAS), ("txt_tarta_da", TARTA_DA, FILAS), ("txt_tarta_come", TARTA_COME, FILAS),
               ("txt_partera", PARTERA_DICE, FILAS), ("txt_nota", NOTA, FILAS), ("txt_nota_bebe", NOTA_BEBE, FILAS)]

    errores, hoja = [], []
    salida = [
        "/* Generado por herramientas/textos_pretendientes.py (no editar a mano).",
        " * Textos del mod ya codificados en el formato del juego: byte de control",
        " * cada 8 caracteres, [TEXTEND] y relleno a 4 bytes. Uno por rival, en el",
        " * orden Harris, Gray, Jeff, Cliff, Kai. Con largo 0 es una frase del juego:",
        " * se lee de la ROM por su banco y su número. */",
        "",
        "typedef struct {",
        "    u16 largo;",
        "    u16 banco;",
        "    u16 mensaje;",
        "    const u8* datos;",
        "} TextoPret;",
        "",
    ]
    propias = originales = 0
    for nombre, textos, filas in grupos:
        entradas = []
        for r, e in enumerate(textos):
            suyo = nombre.split("_")[-1].capitalize()  # los que van por turno llevan su nombre
            quien = suyo if suyo in RIVALES else QUIEN[nombre][r] if nombre in QUIEN else RIVALES[r]
            donde = f"{nombre}[{r}]"
            if e[0] == "juego":
                _, banco, n = e
                t = del_juego(banco, n)
                if macro(banco) not in macros:
                    errores.append(f"{donde}: no existe {macro(banco)}")
                if f"[CHARACTER_AVATAR:{quien.upper()}_" not in t:
                    errores.append(f"{donde}: {banco} {n} no lo dice {quien}: {t!r}")
                if con_genero(nombre, t):
                    errores.append(f"{donde}: {banco} {n} lleva género: {t!r}")
                entradas.append(f"{{ 0, {macro(banco)}, {n}, 0 }}")
                hoja.append((nombre, quien, "original", f"{banco} {n}", t))
                originales += 1
                continue
            _, texto, origen = e
            errores += comprobar(donde, texto, filas, palabras | {quien.lower()})
            datos = cod.encode_text(texto)
            if len(datos) > BUFER:
                errores.append(f"{donde}: {len(datos)} bytes")
            var = f"{nombre}_{r}"
            salida.append(f"/* {texto!r} */")
            salida.append(f"static const u8 {var}[{len(datos)}] = {{")
            for i in range(0, len(datos), 16):
                salida.append("    " + ", ".join(f"0x{x:02X}" for x in datos[i:i + 16]) + ",")
            salida.append("};")
            entradas.append(f"{{ {len(datos)}, 0, 0, {var} }}")
            hoja.append((nombre, quien, "mod", origen, texto))
            propias += nombre != "txt_boda"
        salida.append(f"static const TextoPret {nombre}[{len(entradas)}] = {{ " + ", ".join(entradas) + " };")
        salida.append("")
    for n, t in por_turno.items():
        salida.append(f"static const TextoPret* const txt_{n}[5] = {{ " + ", ".join(f"txt_{n}_{r.lower()}" for r in RIVALES) + " };")
        salida.append(f"static const u8 cuantas_{n}[5] = {{ " + ", ".join(str(len(c)) for c in t) + " };")
    salida.append("")
    salida.append("static const TextoPret* const txt_corazon[5] = { " + ", ".join(f"txt_corazon_{r.lower()}" for r in RIVALES) + " };")
    salida.append("static const u8 cuantas_corazon[5] = { " + ", ".join(str(len(CORAZON[r])) for r in RIVALES) + " };")
    salida.append("")
    salida.append("static const TextoPret* const txt_fechas[5] = { " + ", ".join(f"txt_fechas_{r.lower()}" for r in RIVALES) + " };")
    salida.append("static const u8 cuantas_fechas[5] = { " + ", ".join(str(len(FECHAS[r])) for r in RIVALES) + " };")
    salida.append("")
    salida.append("/* De quién y cuál es la que cambia cada una de txt_hijo_adoptado. */")
    salida.append("static const u16 cual_hijo_adoptado[][2] = { " + ", ".join(f"{{ {macro(b)}, {n} }}" for b, n, _ in ADOPTADO) + " };")
    salida.append("")
    salida.append("/* Frases de cada día que también valen para tu marido. */")
    for r in RIVALES:
        for n in VALE[r]:
            t = limpio(del_juego(r.lower(), n))
            hoja.append(("vale", r, "original", f"{r.lower()} {n}", del_juego(r.lower(), n)))
            if re.search(r"\b(Maria|Popuri|Karen|wife|husband|married|the daughter)\b", t):
                errores.append(f"vale {r} {n}: {t}")
        salida.append(f"static const u8 vale_{r.lower()}[] = {{ " + ", ".join(map(str, VALE[r])) + ", 0xFF };")
    salida.append("static const u8* const vale_casado[5] = { " + ", ".join(f"vale_{r.lower()}" for r in RIVALES) + " };")
    hoja += [("txt_baile", r, "original", f"flowerFestival {n}", del_juego("flowerFestival", n)) for r, n in BAILE.items()]
    if errores:
        sys.exit("\n".join(errores))
    Path("mod/src/textos_pretendientes.h").write_text("\n".join(salida) + "\n", encoding="utf-8", newline="\n")
    print(f"textos: {propias} del mod, {originales} del juego por su número, {sum(map(len, VALE.values()))} de cada día que se quedan")
    if "--hoja" in sys.argv:
        Path(sys.argv[sys.argv.index("--hoja") + 1]).write_text(json.dumps(hoja, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
