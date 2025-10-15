import os, random, pickle
from PIL import Image
import streamlit as st

# Paths...
pth_out = r'\\10.99.68.178\ashleyex\Type_1_diabetes\HE2IHC\tiles4analysis_2025'
path_gt1 = os.path.join(pth_out, 'he_gt')
path_gt2  = os.path.join(pth_out, 'ihc_gt')
path1     = os.path.join(pth_out, 'ihc_i2sb')
path2     = os.path.join(pth_out, 'ihc_p2p')
path3     = os.path.join(pth_out, 'ihc_pp2p')
output_folder = pth_out

def get_common_images():
    imgs = set(os.listdir(path_gt1)) & set(os.listdir(path_gt2)) & \
           set(os.listdir(path1)) & set(os.listdir(path2)) & set(os.listdir(path3))
    imgs = [f for f in imgs if f.lower().endswith(('jpg', 'jpeg', 'png', 'bmp', 'tif'))]
    return sorted(imgs)

common_images = get_common_images()
max_possible = len(common_images)
if max_possible < 1:
    st.error("Not enough common files in all five directories.")
    st.stop()

# -------- STATE: Which page? Welcome (select rounds) or eval? -----------
if 'page' not in st.session_state:
    st.session_state.page = 'welcome'    # Initial "slide"

# -------- WELCOME PAGE (choose num_rounds) -------------------

if st.session_state.page == 'welcome':
    st.title("How many rounds of images do you want to rate?")

    num_rounds = st.number_input(
        "enter numerical numbers (i.e. 5)",
        min_value=1, max_value=max_possible,
        value=min(max_possible, 20), step=1,
        help=f"Maximum possible: {max_possible}",
        key="welcome_num_rounds"
    )

    if st.button("Start Image Evaluation"):
        st.session_state.num_rounds = num_rounds
        st.session_state.selected_images = random.sample(common_images, st.session_state.num_rounds)
        st.session_state.current_idx = 0
        st.session_state.results = {}
        st.session_state.shuffled = {}
        st.session_state.page = 'eval'    # Move to evaluation!
        st.experimental_rerun()           # Rerun to immediately show next slide

    st.stop()  # Don't process anything else

# ----------- IMAGE EVALUATION PAGE ---------------

num_rounds = st.session_state.num_rounds

# st.markdown("#### (If you wish to start over with a new number of rounds, use the button below)")

# # BUTTON: Reset to Welcome
# if st.button("Reset for new number of rounds"):
#     for key in ['num_rounds', 'selected_images', 'current_idx', 'results', 'shuffled']:
#         if key in st.session_state:
#             del st.session_state[key]
#     st.session_state.page = 'welcome'
#     st.experimental_rerun()

def get_paths(img_name):
    return {
        'HE_GT': os.path.join(path_gt1, img_name),
        'IHC_GT': os.path.join(path_gt2, img_name),
        'I2SB': os.path.join(path1, img_name),
        'P2P': os.path.join(path2, img_name),
        'PP2P': os.path.join(path3, img_name)
    }

# Done?
if st.session_state.current_idx >= num_rounds:
    st.success("Completed all rounds!")
    filename = st.text_input("Enter output file name (without extension):", key='out_fname', value="scores_user1")
    if st.button("Save Results as PKL", key='savebtn'):
        out_path = os.path.join(output_folder, filename.strip() + ".pkl")
        with open(out_path, 'wb') as f:
            pickle.dump(st.session_state.results, f)
        st.success(f'Results saved to {out_path}')
        # Optional: download button
        with open(out_path, 'rb') as f:
            st.download_button("Download Results PKL", f, file_name=f"{filename.strip()}.pkl")
    st.stop()

img_name = st.session_state.selected_images[st.session_state.current_idx]
paths = get_paths(img_name)

if 'shuffled' not in st.session_state:
    st.session_state.shuffled = {}
method_keys = ['I2SB', 'P2P', 'PP2P']
method_labels = ['IM1', 'IM2', 'IM3']
if img_name not in st.session_state.shuffled:
    shuffled_keys = method_keys[:]
    random.shuffle(shuffled_keys)
    label_mapping = dict(zip(shuffled_keys, method_labels))
    st.session_state.shuffled[img_name] = {'keys': shuffled_keys, 'labels': label_mapping}
else:
    shuffled_keys = st.session_state.shuffled[img_name]['keys']
    label_mapping = st.session_state.shuffled[img_name]['labels']

IMAGE_WIDTH = 220

# Row 1: GTs
row1 = st.columns(2)
with row1[0]:
    st.markdown('**real HE**')
    st.image(Image.open(paths['HE_GT']), width=IMAGE_WIDTH)
with row1[1]:
    st.markdown('**real IHC**')
    st.image(Image.open(paths['IHC_GT']), width=IMAGE_WIDTH)

# Row 2: Synths
row2 = st.columns(3)
for i in range(3):
    with row2[i]:
        label = label_mapping[shuffled_keys[i]]
        st.markdown(f'**{label}**')
        st.image(Image.open(paths[shuffled_keys[i]]), width=IMAGE_WIDTH)

rank_options = [label_mapping[key] for key in shuffled_keys]
current_round_idx = st.session_state.current_idx

st.markdown("#### Please rank the **pathological likeness** of IM1, IM2, and IM3")
r1 = st.multiselect(
    "drag names in the order of best to worst",
    rank_options, default=None, key=f"rank1_{current_round_idx}",
    help="Drag to rank 1-2-3 (1 is the best)"
)
st.markdown("#### Please rank the **matching to real IHC** of IM1, IM2, and IM3")

r2 = st.multiselect(
    "drag names in the order of best to worst",
    rank_options, default=None, key=f"rank2_{current_round_idx}",
    help="Drag to rank 1-2-3 (1 is the best)"
)

if st.button("Submit and Next", disabled=not(r1 and r2 and (len(r1)==3) and (len(r2)==3))):
    pl_scores = []
    gt_scores = []
    for k in method_keys:  # in i2sb, p2p, pp2p order
        label = label_mapping[k]
        pl_scores.append(r1.index(label) + 1)
        gt_scores.append(r2.index(label) + 1)
    st.session_state.results[img_name] = {
        'pathological_liking': pl_scores,
        'best_match_gt': gt_scores
    }

    st.session_state.current_idx += 1
    st.session_state.rank1 = []
    st.session_state.rank2 = []
    # Setup next round shuffle
    if st.session_state.current_idx < num_rounds:
        next_name = st.session_state.selected_images[st.session_state.current_idx]
        if next_name not in st.session_state.shuffled:
            shuffled_keys = method_keys[:]
            random.shuffle(shuffled_keys)
            label_mapping = dict(zip(shuffled_keys, method_labels))
            st.session_state.shuffled[next_name] = {'keys': shuffled_keys, 'labels': label_mapping}
    st.experimental_rerun()