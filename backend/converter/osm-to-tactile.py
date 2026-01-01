#!/usr/bin/python3 -u

import argparse
import re
import os
import subprocess
import json
import shutil

script_dir = os.path.dirname(os.path.realpath(__file__))

def do_cmdline():
    parser = argparse.ArgumentParser(description='''Convert .osm file into a tactile map. Writes one or more .stl files in thee input file's directory.''')
    parser.add_argument('input', metavar='OSM_FILE', help='input file path')
    parser.add_argument('--foreground', action='store_true', help="open Blender UI, and don't perform STL export")
    parser.add_argument('--scale', metavar='N', type=int, default=3100, help="scale to print in, default 1 : 3100")
    parser.add_argument('--marker1', metavar='MARKER', help="first marker's position relative to top left corner")
    parser.add_argument('--diameter', metavar='METERS', type=int, required=True, help="larger of map area x and y diameter in meters")
    parser.add_argument('--size', metavar='CM', type=float, required=True, help="print size in cm")
    parser.add_argument('--no-borders', action='store_true', help="don't draw borders around the edges")
    parser.add_argument('--exclude-buildings', action='store_true', help="don't include buildings")
    args = parser.parse_args()
    return args

def subprocess_output(cmd, env=None):
    print("running: " + " ".join(cmd) + "  " + str(env))
    en = os.environ.copy()
    if env:
        en.update(env)
    try:
        output_bytes = subprocess.check_output(cmd, stderr=subprocess.STDOUT, env=en)
        # Try UTF-8 first, fall back to system default with error handling
        try:
            return output_bytes.decode("utf-8")
        except UnicodeDecodeError:
            # On Windows, Java output might be in system default encoding
            import sys
            encoding = sys.getdefaultencoding() or 'latin-1'
            return output_bytes.decode(encoding, errors='replace')
    except subprocess.CalledProcessError as e:
        # Try to decode error output
        try:
            error_msg = e.output.decode("utf-8")
        except UnicodeDecodeError:
            import sys
            encoding = sys.getdefaultencoding() or 'latin-1'
            error_msg = e.output.decode(encoding, errors='replace')
        print("subprocess failed with error code: {}".format(error_msg))
        raise e

def run_osm2world(input_path, output_path, scale, exclude_buildings):
    # OSM2World should be in converter/OSM2World (symlink) or at project root
    osm2world_path = os.path.join(script_dir, 'OSM2World', 'build', 'OSM2World.jar')
    if not os.path.exists(osm2world_path):
        # Try project root (original touch-mapper location)
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(script_dir)))
        osm2world_path = os.path.join(project_root, 'testproj', 'touch-mapper', 'OSM2World', 'build', 'OSM2World.jar')
    if not os.path.exists(osm2world_path):
        # Try original location relative to this script
        original_root = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(script_dir))), 'testproj', 'touch-mapper')
        osm2world_path = os.path.join(original_root, 'OSM2World', 'build', 'OSM2World.jar')
    if not os.path.exists(osm2world_path):
        raise Exception(f"OSM2World.jar not found. Please ensure OSM2World is built in the original touch-mapper location or create a symlink.")
    #print(osm2world_path + " " + input_path + " " + output_path)
    cmd = [
        'java', '-Xmx1G',
        '-jar', osm2world_path,
        '-i', input_path,
        '-o', output_path]
    output = subprocess_output(cmd, { 'TOUCH_MAPPER_SCALE': str(scale), 'TOUCH_MAPPER_EXTRUDER_WIDTH': '0.5', 'TOUCH_MAPPER_EXCLUDE_BUILDINGS': ('true' if exclude_buildings else 'false') })
    print(output)

    # Find bounds from output
    m = re.compile(r'.*Map-boundary:\[ minX=([0-9.-]+) minZ=([0-9.-]+) maxX=([0-9.-]+) maxZ=([0-9.-]+) \]', re.DOTALL).match(output)
    if not m:
        raise Exception("Couldn't find map bounds from OSM2World output")
    bounds = {
        'minX': float(m.group(1)),
        'minY': float(m.group(2)), # change from Z to Y
        'maxX': float(m.group(3)),
        'maxY': float(m.group(4)), # change from Z to Y
    }

    # Find Object-infos - it's a JSON object that might span multiple lines
    # Find the start of Object-infos:[ and then find the matching closing bracket
    obj_info_start = output.find('Object-infos:[')
    if obj_info_start == -1:
        raise Exception("Couldn't find object infos from OSM2World output")
    
    # Start after "Object-infos:["
    start_pos = obj_info_start + len('Object-infos:[')
    
    # Find the matching closing bracket by counting brackets
    bracket_count = 1
    pos = start_pos
    while pos < len(output) and bracket_count > 0:
        if output[pos] == '[':
            bracket_count += 1
        elif output[pos] == ']':
            bracket_count -= 1
        pos += 1
    
    if bracket_count != 0:
        raise Exception("Couldn't find matching closing bracket for object infos")
    
    # Extract the JSON string (everything between the brackets)
    json_str = output[start_pos:pos-1]
    object_infos = json.loads(json_str)

    return ({
        'objectInfos': object_infos,
        'bounds': bounds
    })

def run_blender(obj_path, bounds, args):
    # Check environment variable first
    blender_dir = os.environ.get('TOUCH_MAPPER_BLENDER_DIR')
    if blender_dir and os.path.exists(blender_dir):
        blender_dir = os.path.normpath(blender_dir)
    else:
        blender_dir = None
        
        # Try to find system Blender installation (Windows)
        if os.name == 'nt':
            # Try shutil.which first
            blender_exe = shutil.which('blender')
            if blender_exe and os.path.exists(blender_exe):
                # Get directory containing blender.exe
                blender_dir = os.path.dirname(os.path.abspath(blender_exe))
                print(f"Found system Blender at: {blender_dir}")
            else:
                # Fallback: Check common Windows installation paths
                common_paths = [
                    r"C:\Program Files\Blender Foundation",
                    r"C:\Program Files (x86)\Blender Foundation",
                ]
                for base_path in common_paths:
                    if os.path.exists(base_path):
                        # Look for Blender directories
                        try:
                            for item in os.listdir(base_path):
                                blender_path = os.path.join(base_path, item)
                                if os.path.isdir(blender_path):
                                    blender_exe = os.path.join(blender_path, 'blender.exe')
                                    if os.path.exists(blender_exe):
                                        blender_dir = blender_path
                                        print(f"Found system Blender at: {blender_dir}")
                                        break
                            if blender_dir:
                                break
                        except (OSError, PermissionError):
                            continue
        
        if not blender_dir:
            # Try multiple locations for blender
            # script_dir is converter/ directory
            blender_dirs = [
                os.path.join(script_dir, 'blender'),  # Local symlink (converter/blender)
                os.path.join(os.path.dirname(script_dir), 'blender'),  # Parent directory (backend/blender)
            ]
            
            # Try original touch-mapper location - multiple possible paths
            possible_roots = [
                os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(script_dir))), 'testproj', 'touch-mapper'),
                os.path.join(os.path.dirname(os.path.dirname(script_dir)), 'testproj', 'touch-mapper'),
                os.path.join(os.path.dirname(script_dir), '..', '..', 'testproj', 'touch-mapper'),
            ]
            
            for root in possible_roots:
                root = os.path.normpath(root)
                if os.path.exists(root):
                    blender_dirs.extend([
                        os.path.join(root, 'converter', 'blender'),  # Symlink location
                        os.path.join(root, 'blender'),  # Actual location
                    ])
                    break
            
            for test_dir in blender_dirs:
                test_dir = os.path.normpath(test_dir)
                if os.path.exists(test_dir):
                    blender_dir = test_dir
                    break
        
        if not blender_dir:
            # Provide helpful error message
            error_msg = f"Blender directory not found. Tried locations:\n"
            if os.name == 'nt':
                error_msg += "  - System PATH (checked for 'blender' command)\n"
            error_msg += "\nOptions:\n"
            error_msg += "  1. Set TOUCH_MAPPER_BLENDER_DIR environment variable to Blender directory\n"
            error_msg += "  2. Create a symlink: converter/blender -> ../../testproj/touch-mapper/blender\n"
            error_msg += "  3. Copy Blender to one of the locations above\n"
            if os.name == 'nt':
                error_msg += "  4. Install Blender and add it to your system PATH\n"
            raise Exception(error_msg)
    
    blender_env = os.environ.copy()
    # LD_LIBRARY_PATH is Unix-specific, skip on Windows
    if os.name != 'nt':
        blender_env['LD_LIBRARY_PATH'] = os.path.join(blender_dir, 'lib') + ":" + blender_env.get('LD_LIBRARY_PATH', '')
    
    # Find blender executable - try different names and locations
    blender_path = None
    possible_names = ['blender.exe', 'blender']
    
    # First try directly in blender_dir
    for name in possible_names:
        test_path = os.path.join(blender_dir, name)
        if os.path.exists(test_path):
            blender_path = test_path
            break
    
    # If not found, try in subdirectories (Blender might be in a versioned folder like blender-2.93.18-linux-x64)
    if not blender_path:
        for root, dirs, files in os.walk(blender_dir):
            for name in possible_names:
                test_path = os.path.join(root, name)
                if os.path.exists(test_path):
                    blender_path = test_path
                    break
            if blender_path:
                break
    
    if not blender_path:
        raise Exception(f"Blender executable not found in {blender_dir}. Tried: {possible_names}. Please ensure Blender is installed.")
    obj_to_tactile_path = os.path.abspath(os.path.join(script_dir, 'obj-to-tactile.py'))
    if not os.path.exists(obj_to_tactile_path):
        raise Exception(f"obj-to-tactile.py not found at: {obj_to_tactile_path}")
    blender_args = [
        #'--debug',
        '-noaudio',
        '--factory-startup',
    ]
    script_args = [
        '--scale', str(args.scale),
        '--min-x', str(bounds['minX']),
        '--min-y', str(bounds['minY']),
        '--max-x', str(bounds['maxX']),
        '--max-y', str(bounds['maxY']),
        '--diameter', str(args.diameter),
        '--size', str(args.size),
    ]
    if args.foreground:
        script_args.append('--no-stl-export')
    else:
        blender_args.append('--background')
    if args.no_borders:
        script_args.append('--no-borders')
    if args.marker1:
        script_args.extend(('--marker1', args.marker1))
    # Make obj_path absolute too
    obj_path_abs = os.path.abspath(obj_path)
    
    cmd = [blender_path] + blender_args + ['--python', obj_to_tactile_path, '--'] + script_args + [obj_path_abs]
    output = subprocess_output(cmd)
    
    # Strip junk output by OBJ importer
    output = re.sub("Warning Cannot scanfill, fallback on a triangle fan.\n", '', output)
    output = re.sub("convertViewVec: called in an invalid context\n", '', output)
    
    print("----------- obj-to-tactile.py output: -----------")
    print(output)
    print("----------- end obj-to-tactile.py output -----------")
    
    # Check for errors in Blender output
    if "OSError" in output or "Error" in output or "could not be opened" in output.lower():
        error_lines = [line for line in output.split('\n') if 'Error' in line or 'OSError' in line or 'could not' in line.lower()]
        if error_lines:
            raise Exception(f"Blender error: {'; '.join(error_lines[:3])}")
    
    # Find some info from the output
    meta = {}
    iterator = re.compile('^META-START:({.+}):META-END$', re.MULTILINE).finditer(output)
    for match in iterator:
        entry_json = match.group(1);
        meta.update(json.loads(entry_json))
    
    # Check if STL files were created (they should be in the same directory as obj_path)
    obj_dir = os.path.dirname(obj_path_abs)
    stl_files = ['map.stl', 'map-ways.stl', 'map-rest.stl']
    created_stls = [f for f in stl_files if os.path.exists(os.path.join(obj_dir, f))]
    if not created_stls:
        raise Exception("Blender did not create any STL files. Check the output above for errors.")
    
    return meta

def print_size(scale, bounds):
    sizeX = bounds['maxX'] - bounds['minX']
    sizeY = bounds['maxY'] - bounds['minY']
    print("Map is {:.0f} x {:.0f} meters. Selected scale {:.0f} will result in a {:.0f} x {:.0f} mm print.".format(sizeX, sizeY, scale, sizeX / scale * 1000 , sizeY / scale * 1000))

def main():
    # Handle command line
    args = do_cmdline()
    osm_path = args.input
    input_basename, input_extension = os.path.splitext(osm_path)
    if input_extension.lower() != '.osm':
        raise Exception("input file must have extension .osm")
    input_dir = os.path.dirname(osm_path)

    # Run OSM2World
    obj_path = input_basename + '.obj'
    meta = run_osm2world(osm_path, obj_path, args.scale, args.exclude_buildings)

    print_size(args.scale, meta['bounds'])

    # Run Blender
    meta_path = input_basename + '-meta.json'
    blender_meta = run_blender(obj_path, meta['bounds'], args)
    meta.update(blender_meta)
    with open(meta_path, 'w') as f:
        f.write(json.dumps(meta))


if __name__ == "__main__":
    main()
    print("osm-to-tactile finished successfully")

