# Boligbud

Boligbud er en Streamlit-app, der estimerer sandsynligheden for, at et boligbud bliver accepteret i et simuleret boligmarked.

## Problemstilling

Hvordan kan jeg estimere chancen for at få en bolig ud fra buddets størrelse, et eventuelt salgsforbehold og oplysninger om boligen? Jeg vil især undersøge, hvordan estimatet ændrer sig med og uden andre bud, og hvad appen kan vise, når køberen svarer **Ved ikke** til, om der er konkurrence.

## Løsning

Jeg trænede to beslutningstræer i Jupyter-notebooks på simulerede bud og eksporterede modellerne med Joblib. Modellerne løser hver sin klassifikationsopgave.

| Model | Én række pr. | Hvad modellen estimerer |
|---|---|---|
| Konkurrencemodel | Budrunde | Sandsynligheden for andre bud ud fra liggetid, boligtype, postnummer og om prisen er sat ned. |
| Acceptmodel | Bud | Sandsynligheden for accept ud fra buddet i procent af den nuværende udbudspris, liggetid, salgsforbehold, andre bud, boligtype, postnummer og prisfald i procent. |

Når køberen svarer **Ja** eller **Nej** til, om der er andre bud, bruger appen acceptmodellen direkte med det valgte svar. Ved **Ved ikke** beregner acceptmodellen et estimat både med og uden konkurrence for det samme bud. Appen kombinerer de to estimater med sandsynligheden for andre bud fra konkurrencemodellen.

> Samlet acceptchance = (1 − sandsynlighed for andre bud) × acceptchance uden konkurrence + sandsynlighed for andre bud × acceptchance med konkurrence.

Brugeren vælger sit bud på en slider. Appen opdaterer budbeløbet i kroner og den estimerede chance for at få boligen. Prisfaldet beregnes ud fra den oprindelige og den nuværende udbudspris.

## Resultater

Konkurrencetræet fik **62,1 % korrekte klassifikationer** på 2.449 simulerede testbudrunder. Et gæt, der altid sagde *ingen konkurrence*, ramte 54,9 % på de samme runder.

Den første acceptmodel med syv features og maksimal dybde 7 ramte **84,7 % af 4.000 simulerede testbud**. Til sammenligning ramte et gæt, der altid sagde *afvist*, 69,4 %. De 84,7 % gælder versionen fra før ændringen af minimumsstørrelsen på bladene.

Under afprøvningen i appen faldt acceptestimatet fra **6,7 % til 0,0 %**, da jeg hævede et bud fra 95,3 % til 96,3 % af udbudsprisen med de andre oplysninger faste. Ved 96,3 % endte buddet i et blad med 33 træningsbud, hvor ingen var accepteret. Jeg afprøvede derfor forskellige minimumsstørrelser for bladene.

| Acceptmodel | Brier-score på valideringssættet |
|---|---:|
| Beslutningstræ med mindst 1 bud pr. blad | 0,1052 |
| Beslutningstræ med mindst 50 bud pr. blad | 0,1015 |
| Beslutningstræ med mindst 100 bud pr. blad | 0,1032 |
| XGBoost | 0,0993 |

En lavere Brier-score betyder, at sandsynlighederne samlet ligger tættere på de observerede udfald målt med kvadreret fejl. Jeg valgte **beslutningstræet med mindst 50 bud pr. blad** til appen. Efter geneksport steg estimatet fra **12,2 % til 21,3 %** for det samme eksempel. XGBoost gav en lidt lavere Brier-score, men med beslutningstræet kan jeg følge et konkret bud gennem træet og vise, hvilke træningsbud estimatet bygger på.

Resultaterne beskriver et **simuleret boligmarked**. Estimaternes nøjagtighed på faktiske boligbud er ikke undersøgt.

## Kør appen

Med `uv` installeret kan appen startes fra projektmappen:

```sh
uv run streamlit run app.py
```

Læg `competition_model.joblib` og `acceptance_model.joblib` ved siden af `app.py`.
