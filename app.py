from pathlib import Path

import pandas as pd
import streamlit as st
from joblib import load


APPMAPPE = Path(__file__).resolve().parent


@st.cache_resource
def indlaes_modeller():
    acceptmodel = load(APPMAPPE / "acceptance_model.joblib")
    konkurrencemodel = load(APPMAPPE / "competition_model.joblib")
    return acceptmodel, konkurrencemodel


def vis_procent(sandsynlighed):
    return f"{sandsynlighed:.1%}".replace(".", ",")


st.set_page_config(page_title="Boligbud", page_icon="🏠")

logo = APPMAPPE /"assets" / "Boligbud_logo.png"
if logo.is_file():
    st.image(str(logo), width=280)
else:
    st.title("Boligbud")

st.caption("Estimat baseret på simulerede budrunder")

try:
    acceptmodel, konkurrencemodel = indlaes_modeller()
except FileNotFoundError:
    st.error(
        "Læg acceptance_model.joblib og competition_model.joblib "
        "i samme mappe som app.py."
    )
    st.stop()

# Hent boligtyperne fra acceptmodellens trænede encoder.
encoder = (
    acceptmodel.named_steps["columntransformer"]
    .named_transformers_["kategorier"]
)
boligtyper = encoder.categories_[0].tolist()

udbudspris = st.number_input(
    "Nuværende udbudspris (kr.)", min_value=1, value=None, step=10_000
)

oprindelig_udbudspris = st.number_input(
    "Oprindelig udbudspris (kr.)",
    min_value=1,
    value=None,
    step=10_000,
    help="Indtast samme pris som ovenfor, hvis udbudsprisen ikke har ændret sig.",
)

prisfald = None

if udbudspris is not None and oprindelig_udbudspris is not None:
    prisforskel = oprindelig_udbudspris - udbudspris
    prisfald = max(0.0, 100 * prisforskel / oprindelig_udbudspris)

    st.caption(f"Beregnet prisfald: {prisfald:.2f} %".replace(".", ","))

liggetid = st.number_input(
    "Liggetid i dage", min_value=0, value=None, step=1
)
boligtype = st.selectbox("Boligtype", boligtyper, index=None)
postnummer = st.number_input(
    "Postnummer", min_value=1000, max_value=9999, value=None, step=1
)


salgsforbehold = st.checkbox("Buddet har forbehold for salg af egen bolig")
konkurrence = st.radio(
    "Er der andre bud?", ["Nej", "Ja", "Ved ikke"], index=None
)

budprocent = st.slider(
    "Dit bud i procent af udbudsprisen",
    min_value=80.0,
    max_value=120.0,
    value=96.0,
    step=0.1,
    format="%.1f%%",
    disabled=udbudspris is None,
)

if udbudspris is not None:
    bud_i_kroner = round(udbudspris * budprocent / 100)
    beloeb = f"{bud_i_kroner:,}".replace(",", ".")
    st.metric("Dit bud i kroner", f"{beloeb} kr.")

if any(
    vaerdi is None
    for vaerdi in (udbudspris, liggetid, boligtype, postnummer, prisfald, konkurrence)
):
    st.info("Udfyld bolig- og budoplysningerne for at se chancen for at få boligen.")
    st.stop()

bolig = {
    "liggetid_dage": liggetid,
    "boligtype": boligtype,
    "postnummer": postnummer,
}
budoplysninger = {
    **bolig,
    "bud_pct_af_udbudspris": budprocent,
    "salgsforbehold": int(salgsforbehold),
    "prisfald_pct": prisfald,
}
klasse_accept = list(acceptmodel.classes_).index(1)

if konkurrence == "Ved ikke":
    boliginput = pd.DataFrame([{**bolig, "har_prisfald": int(prisfald > 0)}])

    # Genskab de kodede kolonner fra konkurrencemodellens træning.
    kodet_bolig = pd.get_dummies(
        boliginput, columns=["boligtype", "postnummer"], dtype=int
    ).reindex(columns=konkurrencemodel.feature_names_in_, fill_value=0)

    klasse_konkurrence = list(konkurrencemodel.classes_).index(1)
    p_konkurrence = konkurrencemodel.predict_proba(kodet_bolig)[0, klasse_konkurrence]

    scenarier = pd.DataFrame([
        {**budoplysninger, "andre_bud": 0},
        {**budoplysninger, "andre_bud": 1},
    ])
    uden, med = acceptmodel.predict_proba(scenarier)[:, klasse_accept]
    chance = (1 - p_konkurrence) * uden + p_konkurrence * med

    st.metric("Estimeret chance for at få boligen", vis_procent(chance))

    with st.expander("Se de to scenarier"):
        st.write(f"Sandsynlighed for andre bud: **{vis_procent(p_konkurrence)}**")
        st.write(f"Chance for at få boligen uden andre bud: **{vis_procent(uden)}**")
        st.write(f"Chance for at få boligen med andre bud: **{vis_procent(med)}**")
else:
    budinput = pd.DataFrame([
        {**budoplysninger, "andre_bud": int(konkurrence == "Ja")}
    ])
    chance = acceptmodel.predict_proba(budinput)[0, klasse_accept]
    st.metric("Estimeret chance for at få boligen", vis_procent(chance))