aoi_id=IARPA_001
root_dir=/workspaces/external_datasets/satnerf/root_dir/crops_rpcs_ba_v2/

img_dir=
pan_dir=
output_dir=/workspaces/s2p/s2p-out1
python3 generate_s2p_iarpa.py  --aoi-id IARPA_002 --root-dir ${root_dir} --img-dir /workspaces/external_datasets/satnerf/DFC2019/Track3-NEW-crops --pan-dir /workspaces/external_datasets/satnerf/DFC2019/track3-NEWS-JAXPANfake/pan-crops --idx1 02APR15WV031000015APR02134718-M1BS-500497282050_01_P001_________GA_E0AAAAAAKAAI0 --idx2 02APR15WV031000015APR02134802-M1BS-500276959010_02_P001_________GA_E0AAAAAAKAAH0 --fill --colorize