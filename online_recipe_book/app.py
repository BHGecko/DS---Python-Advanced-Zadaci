import os
import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="Online Recipe Book", page_icon="🍳", layout="wide")
st.title("Online Recipe Book")


def handle_api_error(err: requests.exceptions.RequestException):
    if err.response is not None:
        try:
            detail = err.response.json().get("detail", err.response.text)
        except Exception:
            detail = err.response.text
        st.error(f"Greška sa servera ({err.response.status_code}): {detail}")
    else:
        st.error("Nije moguće povezati se s backend serverom. Provjeri radi li FastAPI na portu 8000.")


# --- API POMOĆNE FUNKCIJE ZA KATEGORIJE ---
def get_categories():
    response = requests.get(f"{API_URL}/categories/", timeout=10)
    response.raise_for_status()
    return response.json()


def create_category(name: str):
    response = requests.post(f"{API_URL}/categories/", json={"name": name}, timeout=10)
    response.raise_for_status()
    return response.json()


def update_category(category_id: int, name: str):
    response = requests.put(f"{API_URL}/categories/{category_id}", json={"name": name}, timeout=10)
    response.raise_for_status()
    return response.json()


def delete_category(category_id: int):
    response = requests.delete(f"{API_URL}/categories/{category_id}", timeout=10)
    response.raise_for_status()
    return response.json()


# --- API POMOĆNE FUNKCIJE ZA RECEPTE ---
def get_recipes(cuisine: str | None = None, difficulty: str | None = None):
    params = {}
    if cuisine:
        params["cuisine"] = cuisine
    if difficulty:
        params["difficulty"] = difficulty
    response = requests.get(f"{API_URL}/recipes/", params=params, timeout=10)
    response.raise_for_status()
    return response.json()


def create_recipe(data: dict):
    response = requests.post(f"{API_URL}/recipes/", json=data, timeout=10)
    response.raise_for_status()
    return response.json()


def update_recipe(recipe_id: int, data: dict):
    response = requests.put(f"{API_URL}/recipes/{recipe_id}", json=data, timeout=10)
    response.raise_for_status()
    return response.json()


def delete_recipe(recipe_id: int):
    response = requests.delete(f"{API_URL}/recipes/{recipe_id}", timeout=10)
    response.raise_for_status()
    return response.json()


# --- NAVIGACIJA ---
page = st.sidebar.selectbox(
    "Odaberi dio aplikacije",
    ["Dashboard", "Manage Recipes", "Manage Categories"]
)

DIFFICULTY_OPTIONS = ["Lako", "Srednje", "Teško"]

# Učitavanje kategorija za sve dijelove aplikacije
try:
    categories = get_categories()
    category_map = {cat["id"]: cat["name"] for cat in categories}
except requests.exceptions.RequestException as e:
    handle_api_error(e)
    st.stop()


# ==========================================
# 1. DASHBOARD
# ==========================================
if page == "Dashboard":
    st.subheader("Pregled recepata i kategorija")

    col_f1, col_f2 = st.columns(2)
    with col_f1:
        filter_cuisine = st.text_input("Filtriraj po vrsti kuhinje (npr. Italijanska, Balkanska):")
    with col_f2:
        filter_difficulty = st.selectbox("Filtriraj po težini:", ["Sve"] + DIFFICULTY_OPTIONS)

    diff_param = None if filter_difficulty == "Sve" else filter_difficulty
    cuisine_param = filter_cuisine.strip() if filter_cuisine.strip() else None

    try:
        recipes = get_recipes(cuisine=cuisine_param, difficulty=diff_param)
    except requests.exceptions.RequestException as e:
        handle_api_error(e)
        st.stop()

    # Statistika na vrhu
    prep_times = [r["prep_time"] for r in recipes if r.get("prep_time")]
    avg_time = f"{round(sum(prep_times) / len(prep_times))} min" if prep_times else "N/A"

    m1, m2, m3 = st.columns(3)
    m1.metric("Prikazano recepata", len(recipes))
    m2.metric("Ukupno kategorija", len(categories))
    m3.metric("Prosječno vrijeme pripreme", avg_time)

    st.divider()
    st.subheader("Recepti")

    if not recipes:
        st.info("Nema pronađenih recepata za zadane filtere.")
    else:
        table_data = []
        for r in recipes:
            table_data.append({
                "ID": r["id"],
                "Naziv": r["name"],
                "Kategorija": category_map.get(r["category_id"], "Bez kategorije"),
                "Kuhinja": r.get("cuisine") or "-",
                "Težina": r.get("difficulty") or "-",
                "Vrijeme (min)": r.get("prep_time") or "-",
                "Opis": r.get("description") or "-",
            })
        st.dataframe(table_data, use_container_width=True, hide_index=True)

        st.markdown("### Detaljni prikaz recepata")
        for r in recipes:
            cat_label = category_map.get(r["category_id"], "Bez kategorije")
            time_label = f" | ⏱️ {r['prep_time']} min" if r.get("prep_time") else ""
            with st.expander(f"🍽️ {r['name']} ({cat_label} • {r.get('difficulty') or 'Nepoznata težina'}{time_label})"):
                if r.get("description"):
                    st.write(f"**Opis:** {r['description']}")
                c1, c2 = st.columns(2)
                with c1:
                    st.markdown("**Sastojci:**")
                    st.write(r.get("ingredients") or "Nisu uneseni.")
                with c2:
                    st.markdown("**Priprema:**")
                    st.write(r.get("instructions") or "Nije unesena.")

    st.divider()
    st.subheader("Kategorije")
    if categories:
        st.dataframe(categories, use_container_width=True, hide_index=True)
    else:
        st.info("Još nema kreiranih kategorija.")


# ==========================================
# 2. MANAGE RECIPES
# ==========================================
elif page == "Manage Recipes":
    st.subheader("Upravljanje receptima")

    cat_options = {"Bez kategorije": None}
    for cat in categories:
        cat_options[f"{cat['name']} (ID: {cat['id']})"] = cat["id"]

    tab_add, tab_edit, tab_delete = st.tabs(["Dodaj recept", "Uredi recept", "Obriši recept"])

    with tab_add:
        with st.form("add_recipe_form", clear_on_submit=True):
            name = st.text_input("Naziv recepta *")
            description = st.text_input("Kratak opis")
            ingredients = st.text_area("Sastojci")
            instructions = st.text_area("Upute za pripremu")
            col1, col2, col3 = st.columns(3)
            with col1:
                cuisine = st.text_input("Vrsta kuhinje (npr. Italijanska)")
            with col2:
                difficulty = st.selectbox("Težina pripreme", DIFFICULTY_OPTIONS)
            with col3:
                prep_time = st.number_input("Vrijeme pripreme (min)", min_value=0, value=0, step=5)

            selected_cat_label = st.selectbox("Kategorija", list(cat_options.keys()))
            submitted = st.form_submit_button("Sačuvaj recept")

            if submitted:
                if not name.strip():
                    st.warning("Naziv recepta je obavezan.")
                else:
                    payload = {
                        "name": name.strip(),
                        "description": description.strip() or None,
                        "ingredients": ingredients.strip() or None,
                        "instructions": instructions.strip() or None,
                        "cuisine": cuisine.strip() or None,
                        "difficulty": difficulty,
                        "prep_time": int(prep_time) if prep_time > 0 else None,
                        "category_id": cat_options[selected_cat_label],
                    }
                    try:
                        create_recipe(payload)
                        st.success(f"Recept '{name}' je uspješno dodan!")
                        st.rerun()
                    except requests.exceptions.RequestException as e:
                        handle_api_error(e)

    with tab_edit:
        try:
            all_recipes = get_recipes()
        except requests.exceptions.RequestException as e:
            handle_api_error(e)
            all_recipes = []

        if not all_recipes:
            st.info("Nema recepata za uređivanje.")
        else:
            recipe_choices = {f"{r['id']} - {r['name']}": r for r in all_recipes}
            selected_key = st.selectbox("Odaberi recept za izmjenu:", list(recipe_choices.keys()))
            current_recipe = recipe_choices[selected_key]

            with st.form(f"edit_recipe_form_{current_recipe['id']}"):
                new_name = st.text_input("Naziv recepta *", value=current_recipe["name"])
                new_desc = st.text_input("Kratak opis", value=current_recipe.get("description") or "")
                new_ing = st.text_area("Sastojci", value=current_recipe.get("ingredients") or "")
                new_inst = st.text_area("Upute za pripremu", value=current_recipe.get("instructions") or "")

                col1, col2, col3 = st.columns(3)
                with col1:
                    new_cuisine = st.text_input("Vrsta kuhinje", value=current_recipe.get("cuisine") or "")
                with col2:
                    curr_diff = current_recipe.get("difficulty")
                    diff_index = DIFFICULTY_OPTIONS.index(curr_diff) if curr_diff in DIFFICULTY_OPTIONS else 0
                    new_diff = st.selectbox("Težina pripreme", DIFFICULTY_OPTIONS, index=diff_index)
                with col3:
                    new_prep = st.number_input(
                        "Vrijeme pripreme (min)",
                        min_value=0,
                        value=int(current_recipe.get("prep_time") or 0),
                        step=5,
                    )

                cat_labels = list(cat_options.keys())
                curr_cat_id = current_recipe.get("category_id")
                default_cat_idx = 0
                for idx, label in enumerate(cat_labels):
                    if cat_options[label] == curr_cat_id:
                        default_cat_idx = idx
                        break

                new_cat_label = st.selectbox("Kategorija", cat_labels, index=default_cat_idx)
                save_edit = st.form_submit_button("Sačuvaj izmjene")

                if save_edit:
                    if not new_name.strip():
                        st.warning("Naziv recepta je obavezan.")
                    else:
                        payload = {
                            "name": new_name.strip(),
                            "description": new_desc.strip() or None,
                            "ingredients": new_ing.strip() or None,
                            "instructions": new_inst.strip() or None,
                            "cuisine": new_cuisine.strip() or None,
                            "difficulty": new_diff,
                            "prep_time": int(new_prep) if new_prep > 0 else None,
                            "category_id": cat_options[new_cat_label],
                        }
                        try:
                            update_recipe(current_recipe["id"], payload)
                            st.success("Recept je uspješno ažuriran!")
                            st.rerun()
                        except requests.exceptions.RequestException as e:
                            handle_api_error(e)

    with tab_delete:
        try:
            all_recipes = get_recipes()
        except requests.exceptions.RequestException as e:
            handle_api_error(e)
            all_recipes = []

        if not all_recipes:
            st.info("Nema recepata za brisanje.")
        else:
            del_choices = {f"{r['id']} - {r['name']}": r["id"] for r in all_recipes}
            del_key = st.selectbox("Odaberi recept za brisanje:", list(del_choices.keys()))
            if st.button("Obriši odabrani recept", type="primary"):
                try:
                    delete_recipe(del_choices[del_key])
                    st.success("Recept je obrisan!")
                    st.rerun()
                except requests.exceptions.RequestException as e:
                    handle_api_error(e)


# ==========================================
# 3. MANAGE CATEGORIES
# ==========================================
elif page == "Manage Categories":
    st.subheader("Upravljanje kategorijama")

    col_c1, col_c2 = st.columns(2)

    with col_c1:
        st.markdown("### Dodaj novu kategoriju")
        with st.form("add_category_form", clear_on_submit=True):
            cat_name = st.text_input("Naziv nove kategorije")
            if st.form_submit_button("Dodaj kategoriju"):
                if not cat_name.strip():
                    st.warning("Unesi naziv kategorije.")
                else:
                    try:
                        create_category(cat_name.strip())
                        st.success(f"Kategorija '{cat_name}' je dodana!")
                        st.rerun()
                    except requests.exceptions.RequestException as e:
                        handle_api_error(e)

    with col_c2:
        st.markdown("### Uredi ili obriši kategoriju")
        if not categories:
            st.info("Nema dostupnih kategorija.")
        else:
            cat_choices = {f"{c['id']} - {c['name']}": c for c in categories}
            sel_cat_key = st.selectbox("Odaberi kategoriju:", list(cat_choices.keys()))
            sel_cat = cat_choices[sel_cat_key]

            with st.form(f"edit_cat_form_{sel_cat['id']}"):
                edited_cat_name = st.text_input("Novi naziv kategorije", value=sel_cat["name"])
                if st.form_submit_button("Promijeni naziv"):
                    if not edited_cat_name.strip():
                        st.warning("Naziv ne može biti prazan.")
                    else:
                        try:
                            update_category(sel_cat["id"], edited_cat_name.strip())
                            st.success("Naziv kategorije je promijenjen!")
                            st.rerun()
                        except requests.exceptions.RequestException as e:
                            handle_api_error(e)

            if st.button("Obriši ovu kategoriju", type="primary"):
                try:
                    delete_category(sel_cat["id"])
                    st.success("Kategorija je obrisana (povezani recepti su ostali sačuvani).")
                    st.rerun()
                except requests.exceptions.RequestException as e:
                    handle_api_error(e)