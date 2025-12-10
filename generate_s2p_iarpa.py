import os
import subprocess
import json
import numpy as np
import random
import glob
import rasterio
import shutil
import datetime
import open3d as o3d
import rasterio as rio
import utm
import rpcm
from scipy import ndimage
from natsort import natsorted

def run_s2p(
    json_path_l,
    json_path_r,
    img_dir,
    out_dir,
    resolution,
    prefix="",
    aoi=None,
    fill=False,
    colorize=False,
):
    # load json data from the selected pair
    data = []
    for p in [json_path_l, json_path_r]:
        with open(p) as f:
            data.append(json.load(f))

    # create s2p config
    img_path1 = os.path.join(img_dir, data[0]["img"])
    img_path2 = os.path.join(img_dir, data[1]["img"])
    config = {
        "images": [
            {"img": img_path1, "rpc": data[0]["rpc"]},
            {"img": img_path2, "rpc": data[1]["rpc"]},
        ],
        "out_dir": ".",
        "dsm_resolution": resolution,
        "rectification_method": "sift",
        "matching_algorithm": "mgm_multi",
        "max_processes": 2,
        "omp_num_threads": 1,
        "do_mesh": True 
    }
    if aoi is None:
        config["roi"] = {"x": 0, "y": 0, "w": data[0]["width"], "h": data[0]["height"]}
    else:
        config["roi_geojson"] = aoi

    # sanity check
    for i in [0, 1]:
        if not os.path.exists(config["images"][i]["img"]):
            raise FileNotFoundError(
                "Could not find {}".format(config["images"][i]["img"])
                )

    # write s2p config to disk
    img_id_l = os.path.splitext(os.path.basename(json_path_l))[0]
    img_id_r = os.path.splitext(os.path.basename(json_path_r))[0]
    s2p_out_dir = os.path.join(out_dir, "{}{}_{}".format(prefix, img_id_l, img_id_r))
    os.makedirs(s2p_out_dir, exist_ok=True)
    config_path = os.path.join(s2p_out_dir, "config.json")
    with open(config_path, "w") as f:
        json.dump(config, f, indent=2)

    # run s2p and redirect output to log file
    log_file = os.path.join(s2p_out_dir, "log.txt")
    if not os.path.exists(os.path.join(s2p_out_dir, "dsm.tif")):
        with open(log_file, "w") as outfile:
            subprocess.run(["s2p", config_path], stdout=outfile, stderr=outfile)

    # if not (fill or colorize):
    #    return

    ply_path = glob.glob(os.path.join(s2p_out_dir, "*/*/*/cloud.ply"))[0]
    cloud = o3d.io.read_point_cloud(ply_path)
    pt_cld = np.asarray(cloud.points)

    ### Fill in the point cloud
    if fill:
        dsm = rio.open(os.path.join(s2p_out_dir, "dsm.tif"))  # .read().squeeze()
        dsm_transform = dsm.transform
        dsm = dsm.read().squeeze()
        H, W = dsm.shape
        spatial_res = 0.3  # in m, TODO more generic

        # Fill-in NaNs first
        dsm_filtered = (
            rio.open(os.path.join(s2p_out_dir, "dsm-filtered.tif")).read().squeeze()
        )

        # Add points corresponding to the filtered regions
        idxs = np.nonzero(
            np.logical_and(np.isnan(dsm), np.logical_not(np.isnan(dsm_filtered)))
        )
        utm_x, utm_y = rio.transform.xy(dsm_transform, idxs[0], idxs[1])
        new_points = np.stack([utm_x, utm_y, dsm_filtered[idxs[0], idxs[1]]], axis=-1)
        cloud.points = o3d.utility.Vector3dVector(
            np.concatenate([np.asarray(cloud.points), new_points], axis=0)
        )
        cloud.colors = o3d.utility.Vector3dVector(
            np.concatenate(
                [np.asarray(cloud.colors), np.zeros_like(new_points)], axis=0
            )
        )

        # Add points for the rest of the NaNs
        idxs = np.nonzero(np.isnan(dsm_filtered))
        utm_x, utm_y = rio.transform.xy(dsm_transform, idxs[0], idxs[1])
        new_points = np.stack(
            [utm_x, utm_y, np.nanmean(dsm) * np.ones_like(utm_x)], axis=-1
        )
        cloud.points = o3d.utility.Vector3dVector(
            np.concatenate([np.asarray(cloud.points), new_points], axis=0)
        )
        cloud.colors = o3d.utility.Vector3dVector(
            np.concatenate(
                [np.asarray(cloud.colors), np.zeros_like(new_points)], axis=0
            )
        )

        dsm_filtered[np.isnan(dsm_filtered)] = np.nanmean(dsm)

        # Compute the number of points that should be added
        hor_jump = np.abs((dsm_filtered[:, 1:] - dsm_filtered[:, :-1]) / spatial_res)
        ver_jump = np.abs((dsm_filtered[1:, :] - dsm_filtered[:-1, :]) / spatial_res)
        total_points = int(np.floor(hor_jump).sum() + np.floor(ver_jump).sum())
        new_points = np.zeros((total_points, 3))

        curr = 0

        idxs = np.nonzero(np.floor(hor_jump))
        for y, x in zip(*idxs):
            npoints = int(np.floor(hor_jump[y, x]))
            new_points[curr : curr + npoints, 0] = y
            new_points[curr : curr + npoints, 1] = x + 0.5
            new_points[curr : curr + npoints, 2] = np.linspace(
                dsm_filtered[y, x], dsm_filtered[y, x + 1], npoints + 2
            )[1:-1]
            curr = curr + npoints

        idxs = np.nonzero(np.floor(ver_jump))
        for y, x in zip(*idxs):
            npoints = int(np.floor(ver_jump[y, x]))
            new_points[curr : curr + npoints, 0] = y + 0.5
            new_points[curr : curr + npoints, 1] = x
            new_points[curr : curr + npoints, 2] = np.linspace(
                dsm_filtered[y, x], dsm_filtered[y + 1, x], npoints + 2
            )[1:-1]
            curr = curr + npoints

        # Transform image-coordinate points to utm points
        utm_x, utm_y = rio.transform.xy(
            dsm_transform, new_points[:, 0], new_points[:, 1]
        )
        new_points[:, 0] = utm_x
        new_points[:, 1] = utm_y

        cloud.points = o3d.utility.Vector3dVector(
            np.concatenate([np.asarray(cloud.points), new_points], axis=0)
        )
        cloud.colors = o3d.utility.Vector3dVector(
            np.concatenate(
                [np.asarray(cloud.colors), np.zeros_like(new_points)], axis=0
            )
        )

    o3d.io.write_point_cloud(ply_path, cloud)

    #### Colorize the point cloud
    ### We colorize the combined point cloud instead. The colors don't match otherwise
    # if colorize:
    #    im = rio.open(os.path.join(img_dir, data[0]["img"])).read() / 255. # Array: [3, H, W], range in [0, 1]
    #    print(np.max(im), np.min(im))
    #    # TODO allow for other regions (IARPA?)
    #    utm_zone_number = 17
    #    utm_zone_letter = 'R'
    #    lat, lon = utm.to_latlon(pt_cld[:, 0], pt_cld[:, 1], utm_zone_number, utm_zone_letter)

    #    rpc = rpcm.RPCModel(data[0]["rpc"], dict_format="rpcm")
    #    col, row = rpc.projection(lon, lat, pt_cld[:, 2])
    #    colors = np.stack([ndimage.map_coordinates(im, [i*np.ones_like(col), row, col], order=3) for i in range(im.shape[0])], axis=-1)
    #    cloud.colors = o3d.utility.Vector3dVector(colors)

    # o3d.io.write_point_cloud(ply_path, cloud)


def eval_s2p(
    aoi_id: str,
    root_dir: str,
    img_dir: str,
    pan_dir: str,
    idx1: str,
    idx2: str,
    output_dir: str = ".",
    resolution: float = 0.5,
    crops: bool = False,
    fill: bool = False,
    colorize: bool = False,
):
    """
    Input:
        aoi_id: Name of the aoi
        root_dir: Path to the RPC folder
        dfc_dir: Path to the data
        output_dir: Path to the output folder
    """

    out_dir = os.path.join(output_dir, "s2p_dsms", aoi_id)
    print("Output dir:", out_dir)
    if os.path.exists(out_dir):
        shutil.rmtree(out_dir)

    selected_pairs_json_paths = [(os.path.join(root_dir, aoi_id, idx1+".json"), os.path.join(root_dir, aoi_id, idx2+".json"))]
    n_pairs = 1

    lonlat_aoi = None

    for t, (json_path_l, json_path_r) in enumerate(selected_pairs_json_paths):
        print("Running s2p ! Pair {} of {}...".format(t + 1, n_pairs))
        run_s2p(
            json_path_l,
            json_path_r,
            os.path.join(pan_dir, aoi_id),
            out_dir,
            resolution,
            aoi=lonlat_aoi,
            prefix="{:02}_".format(t),
            fill=fill,
            colorize=colorize,
        )
        print("...done")
    # shutil.rmtree("s2p_tmp")

    # Combine the point clouds
    s2p_ply_paths = glob.glob(os.path.join(out_dir, "*/*/*/*/cloud.ply"))
    s2p_combined = o3d.geometry.PointCloud()
    s2p_clouds = [o3d.io.read_point_cloud(ply_path) for ply_path in s2p_ply_paths]
    s2p_combined.points = o3d.utility.Vector3dVector(
        np.concatenate([cld.points for cld in s2p_clouds], axis=0)
    )

    if colorize:
        with open(natsorted(glob.glob(os.path.join(root_dir, aoi_id, "*.json")))[0]) as f:
            data = json.load(f)
        # 001 is the only image that isn't color corrected during the fitting procedure so use this one as reference
        im = (
            rio.open(os.path.join(img_dir, aoi_id, data["img"])).read() / 255.0
        )  # Array: [3, H, W], range in [0, 1]
        # TODO allow for other regions (IARPA?)
        utm_zone_number = 21
        utm_zone_letter = "H"
        pt_cld = np.asarray(s2p_combined.points)
        lat, lon = utm.to_latlon(
            pt_cld[:, 0], pt_cld[:, 1], utm_zone_number, utm_zone_letter
        )

        rpc = rpcm.RPCModel(data["rpc"], dict_format="rpcm")
        col, row = rpc.projection(lon, lat, pt_cld[:, 2])
        colors = np.stack(
            [
                ndimage.map_coordinates(im, [i * np.ones_like(col), row, col], order=3)
                for i in range(im.shape[0])
            ],
            axis=-1,
        )
        s2p_combined.colors = o3d.utility.Vector3dVector(colors)
    o3d.io.write_point_cloud(
        f"{output_dir}/cloud_combined_{aoi_id}{'_crops' if crops else ''}_npairs_{n_pairs}{'_colored' if colorize else ''}{'_filled' if fill else ''}.ply",
        s2p_combined,
    )
    # shutil.rmtree(f"{output_dir}/s2p_dsms")


if __name__ == "__main__":
    import tyro

    tyro.cli(eval_s2p)
