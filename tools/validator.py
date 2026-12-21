import argparse
from collections import defaultdict
import json
import os
import sys

from jsonschema import Draft7Validator
from referencing import Registry, Resource

from constants import *
from info.info_entry import CAT_TO_STR, DataEntry
import info.info_file_utils as ifu


SCHEMA_PATH = "../schema"


def validate_files() -> None:
    print("Validating files...")
    # Load schema with shared definitions
    with open(os.path.join(SCHEMA_PATH, "definitions.json")) as f:
        defs_schema = json.load(f)
    defs_resource = Resource.from_contents(defs_schema)
    registry = Registry().with_resource("urn:definitions", defs_resource)

    # Go through yaml files of each type
    for map_type in MAP_TYPES:
        name = MAP_DATA if map_type == MAP_RAM else map_type
        with open(os.path.join(SCHEMA_PATH, name + JSON_EXT)) as f:
            map_schema = json.load(f)
        validator = Draft7Validator(map_schema, registry=registry)

        for game in GAMES:
            paths = ifu.find_yaml_files(game, map_type, True)
            ylists = ifu.load_yaml_files(paths)
            for path, ylist in zip(paths, ylists):
                name = os.path.basename(path)
                print(f"Checking {game} {map_type} {name}...")
                validator.validate(ylist)


def output_yamls() -> None:
    # Find all yaml files
    yaml_files = []
    for game in GAMES:
        for map_type in MAP_TYPES:
            paths = ifu.find_yaml_files(game, map_type)
            yaml_files += [(p, map_type) for p in paths]
    # Parse files and output
    for path, map_type in yaml_files:
        data = ifu.load_yaml_file(path)
        ifile = ifu.parse_obj_list(data, map_type)
        ifile.sort()
        ifu.write_info_file(path, map_type, ifile)
    print("Output YAML files")


def sort_data_by_category(game: str) -> None:
    data: list[DataEntry] = ifu.get_info_file_from_yaml(game, MAP_DATA)
    data_by_cat = defaultdict(list)
    for entry in data:
        cat = CAT_TO_STR[entry.cat] if entry.cat else MAP_DATA
        data_by_cat[cat].append(entry)
    dir_path = os.path.join(YAML_PATH, game, MAP_DATA)
    for cat, entries in data_by_cat.items():
        path = os.path.join(dir_path, f"{cat}{YAML_EXT}")
        ifu.write_info_file(path, MAP_DATA, entries)


def output_jsons() -> None:
    for game in GAMES:
        json_dir = os.path.join(JSON_PATH, game)
        # Convert each map file to json
        for map_type in MAP_TYPES:
            data = ifu.get_info_file_from_yaml(game, map_type)
            obj = ifu.info_file_to_obj(map_type, data)
            path = os.path.join(json_dir, map_type + JSON_EXT)
            with open(path, "w") as f:
                json.dump(obj, f, ensure_ascii=False)
    print("Output JSON files")


def output_refs_jsons() -> None:
    for game in GAMES:
        json_dir = os.path.join(JSON_PATH, game)
        for map_type in [MAP_RAM, MAP_CODE, MAP_DATA]:
            path = os.path.join(YAML_PATH, game, "refs", f"{map_type}{YAML_EXT}")
            obj = ifu.load_yaml_file(path)
            path = os.path.join(json_dir, f"{map_type}_refs{JSON_EXT}")
            with open(path, "w") as f:
                json.dump(obj, f, ensure_ascii=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("validate")
    
    subparsers.add_parser("yaml")
    
    subparsers.add_parser("json")
    
    sort_parser = subparsers.add_parser("sortdata")
    sort_parser.add_argument("game", type=str)

    args = parser.parse_args()

    if args.command == "validate":
        validate_files()
    elif args.command == "yaml":
        output_yamls()
    elif args.command == "json":
        output_jsons()
    elif args.command == "sort_data":
        sort_data_by_category(args.game)
    print("Done")
