aoi_id=IARPA_001
root_dir=/workspaces/external_datasets/satnerf/root_dir/crops_rpcs_ba_v2/

#! The data will be saved on ./
output_dir=/workspaces/s2p/s2p-out1
python3 generate_s2p_iarpa.py  --aoi-id IARPA_002 --root-dir ${root_dir} --img-dir /workspaces/external_datasets/satnerf/DFC2019/Track3-NEW-crops --pan-dir /workspaces/external_datasets/satnerf/DFC2019/track3-PMSI-crops/pan-crops --idx1 02APR15WV031000015APR02134718-M1BS-500497282050_01_P001_________GA_E0AAAAAAKAAI0 --idx2 02APR15WV031000015APR02134802-M1BS-500276959010_02_P001_________GA_E0AAAAAAKAAH0 --fill --colorize --output_space utm
# python3 generate_s2p_iarpa.py  --aoi-id IARPA_002 --root-dir ${root_dir} --img-dir /workspaces/external_datasets/satnerf/DFC2019/Track3-NEW-crops --pan-dir /workspaces/external_datasets/satnerf/DFC2019/track3-PMSI-crops/pan-crops --idx1 22APR15WV031000015APR22140347-M1BS-500497282070_01_P001_________GA_E0AAAAAAKAAL0 --idx2 21MAR15WV031000015MAR21135704-M1BS-500497282060_01_P001_________GA_E0AAAAAAKAAK0 --fill --colorize --output_space utm



python3 generate_s2p_iarpa.py  --aoi-id IARPA_003 --root-dir ${root_dir} --img-dir /workspaces/external_datasets/satnerf/DFC2019/Track3-NEW-crops --pan-dir /workspaces/external_datasets/satnerf/DFC2019/track3-PMSI-crops/pan-crops --idx1 02APR15WV031000015APR02134718-M1BS-500497282050_01_P001_________GA_E0AAAAAAKAAI0 --idx2 03APR15WV031000015APR03140238-M1BS-500497283030_01_P001_________GA_E0AAAAAAKAAK0 --fill --colorize --output_space utm



python3 generate_s2p_iarpa.py  --aoi-id IARPA_001 --root-dir ${root_dir} --img-dir /workspaces/external_datasets/satnerf/DFC2019/Track3-NEW-crops --pan-dir /workspaces/external_datasets/satnerf/DFC2019/track3-PMSI-crops/pan-crops --idx1 03APR15WV031000015APR03140238-M1BS-500497283030_01_P001_________GA_E0AAAAAAKAAK0 --idx2 18DEC15WV031000015DEC18140455-M1BS-500515572010_01_P001_________GA_E0AAAAAAKAAI0 --fill --colorize  --output_space utm