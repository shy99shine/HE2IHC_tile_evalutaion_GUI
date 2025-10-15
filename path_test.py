import os, random, pickle
from PIL import Image
import streamlit as st
#%%
pth_out = r'\\10.99.68.178\ashleyex\Type_1_diabetes\HE2IHC\tiles4analysis_2025'
path_gt1 = os.path.join(pth_out, 'he_gt')
path_gt2  = os.path.join(pth_out, 'ihc_gt')
path1     = os.path.join(pth_out, 'ihc_i2sb')
path2     = os.path.join(pth_out, 'ihc_p2p')
path3     = os.path.join(pth_out, 'ihc_pp2p')
output_folder = pth_out
#%%
# Find common image names
def get_common_images():
    imgs = set(os.listdir(path_gt1)) & set(os.listdir(path_gt2)) & set(os.listdir(path1)) & set(
        os.listdir(path2)) & set(os.listdir(path3))
    imgs = [f for f in imgs if f.lower().endswith(('jpg', 'jpeg', 'png', 'bmp', 'tif'))]
    return sorted(imgs)


common_images = get_common_images()
if len(common_images) < 20:
    st.error("Not enough common files in all five directories.")
    st.stop()

# Pick 20 random images for this session (persist across reruns)
if 'selected_images' not in st.session_state:
    st.session_state.selected_images = random.sample(common_images, 20)
if 'current_idx' not in st.session_state:
    st.session_state.current_idx = 0
if 'results' not in st.session_state:
    st.session_state.results = {}


## Helper: get image paths for round
def get_paths(img_name):
    return {
        'HE_GT': os.path.join(path_gt1, img_name),
        'IHC_GT': os.path.join(path_gt2, img_name),
        'I2SB': os.path.join(path1, img_name),
        'P2P': os.path.join(path2, img_name),
        'PP2P': os.path.join(path3, img_name)
    }


# Display round
img_name = st.session_state.selected_images[st.session_state.current_idx]
paths = get_paths(img_name)

# The 3 images to rank: shuffle for this round but keep fixed across multiple rankings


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

# Display images (first two colums are GTs as before, next three are shuffled methods)
IMAGE_WIDTH = 220  # Adjust as you like

# --- Row 1: GTs ---
row1 = st.columns(2)
with row1[0]:
    st.markdown('**real HE**')
    st.image(Image.open(paths['HE_GT']), width=IMAGE_WIDTH)
with row1[1]:
    st.markdown('**real IHC**')
    st.image(Image.open(paths['IHC_GT']), width=IMAGE_WIDTH)

# --- Row 2: Methods ---
row2 = st.columns(3)
for i in range(3):
    with row2[i]:
        label = label_mapping[shuffled_keys[i]]
        st.markdown(f'**{label}**')
        st.image(Image.open(paths[shuffled_keys[i]]), width=IMAGE_WIDTH)

# For rankings, only show "Method A" etc.
rank_options = [label_mapping[key] for key in shuffled_keys]

# --- Ranking widgets (identical logic, just with new options) ---
current_round_idx = st.session_state.current_idx
st.markdown("#### Please rank the **pathological likeness** of the three rightmost images (best, 2nd best, worst)")
r1 = st.multiselect(
    "Pathological likeness: drag to rank",
    rank_options, default=None, key=f"rank1_{current_round_idx}",
    help="Drag to rank 1-2-3 (first one is 1)"
)
st.markdown("#### Please rank the **matching to GT** of the three rightmost images (best, 2nd best, worst)")

r2 = st.multiselect(
    "Match to GT: drag to rank",
    rank_options, default=None, key=f"rank2_{current_round_idx}",
    help="Drag to rank 1-2-3 (first one is 1)"
)



# --- On save: convert from A/B/C to i2sb/p2p/pp2p ---
if st.button("Submit and Next", disabled=not(r1 and r2 and (len(r1)==3) and (len(r2)==3))):
    # For each canonical method, find its assigned label and its rank
    # e.g., label_mapping = {'P2P':'Method A', 'PP2P':'Method B', 'I2SB':'Method C'}
    # rank_options = ['Method A', 'Method B', 'Method C'], r1 is e.g. ['Method B', 'Method C', 'Method A']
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

    # Next
    st.session_state.current_idx += 1
    st.session_state.rank1 = []
    st.session_state.rank2 = []
    # Clean up shuffle for new round
    if st.session_state.current_idx < 20:
        next_name = st.session_state.selected_images[st.session_state.current_idx]
        if next_name not in st.session_state.shuffled:
            shuffled_keys = ['I2SB', 'P2P', 'PP2P']
            random.shuffle(shuffled_keys)
            label_mapping = dict(zip(shuffled_keys, method_labels))
            st.session_state.shuffled[next_name] = {'keys': shuffled_keys, 'labels': label_mapping}
    st.experimental_rerun()

if st.session_state.current_idx >= len(st.session_state.selected_images):
    st.success("Completed all rounds!")
    filename = st.text_input("Enter output file name (without extension):", key='out_fname', value="scores_user1")
    if st.button("Save Results as PKL", key='savebtn'):
        out_path = os.path.join(output_dir, filename.strip() + ".pkl")
        with open(out_path, 'wb') as f:
            pickle.dump(st.session_state.results, f)
        st.success(f'Results saved to {out_path}')
        # Optional: Allow download
        with open(out_path, 'rb') as f:
            st.download_button("Download Results PKL", f, file_name=f"{filename.strip()}.pkl")
    st.stop()