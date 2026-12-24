# AbletonMCP/init.py
from __future__ import absolute_import, print_function, unicode_literals

from _Framework.ControlSurface import ControlSurface
import os
import socket
import json
import threading
import time
import traceback

# Change queue import for Python 2
try:
    import Queue as queue  # Python 2
except ImportError:
    import queue  # Python 3

# Constants for socket communication
DEFAULT_PORT = 9877
HOST = "127.0.0.1"

def create_instance(c_instance):
    """Create and return the AbletonMCP script instance"""
    return AbletonMCP(c_instance)

class AbletonMCP(ControlSurface):
    """AbletonMCP Remote Script for Ableton Live"""
    
    def __init__(self, c_instance):
        """Initialize the control surface"""
        ControlSurface.__init__(self, c_instance)
        self.log_message("AbletonMCP Remote Script initializing...")
        
        # Socket server for communication
        self.server = None
        self.client_threads = []
        self.server_thread = None
        self.running = False
        
        # Cache the song reference for easier access
        self._song = self.song()
        
        # Start the socket server
        self.start_server()
        
        self.log_message("AbletonMCP initialized")
        
        # Show a message in Ableton
        self.show_message("AbletonMCP: Listening for commands on port " + str(DEFAULT_PORT))
    
    def disconnect(self):
        """Called when Ableton closes or the control surface is removed"""
        self.log_message("AbletonMCP disconnecting...")
        self.running = False
        
        # Stop the server
        if self.server:
            try:
                self.server.close()
            except:
                pass
        
        # Wait for the server thread to exit
        if self.server_thread and self.server_thread.is_alive():
            self.server_thread.join(1.0)
            
        # Clean up any client threads
        for client_thread in self.client_threads[:]:
            if client_thread.is_alive():
                # We don't join them as they might be stuck
                self.log_message("Client thread still alive during disconnect")
        
        ControlSurface.disconnect(self)
        self.log_message("AbletonMCP disconnected")
    
    def start_server(self):
        """Start the socket server in a separate thread"""
        try:
            self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server.bind((HOST, DEFAULT_PORT))
            self.server.listen(5)  # Allow up to 5 pending connections
            
            self.running = True
            self.server_thread = threading.Thread(target=self._server_thread)
            self.server_thread.daemon = True
            self.server_thread.start()
            
            self.log_message("Server started on port " + str(DEFAULT_PORT))
        except Exception as e:
            self.log_message("Error starting server: " + str(e))
            self.show_message("AbletonMCP: Error starting server - " + str(e))
    
    def _server_thread(self):
        """Server thread implementation - handles client connections"""
        try:
            self.log_message("Server thread started")
            # Set a timeout to allow regular checking of running flag
            self.server.settimeout(1.0)
            
            while self.running:
                try:
                    # Accept connections with timeout
                    client, address = self.server.accept()
                    self.log_message("Connection accepted from " + str(address))
                    self.show_message("AbletonMCP: Client connected")
                    
                    # Handle client in a separate thread
                    client_thread = threading.Thread(
                        target=self._handle_client,
                        args=(client,)
                    )
                    client_thread.daemon = True
                    client_thread.start()
                    
                    # Keep track of client threads
                    self.client_threads.append(client_thread)
                    
                    # Clean up finished client threads
                    self.client_threads = [t for t in self.client_threads if t.is_alive()]
                    
                except socket.timeout:
                    # No connection yet, just continue
                    continue
                except Exception as e:
                    if self.running:  # Only log if still running
                        self.log_message("Server accept error: " + str(e))
                    time.sleep(0.5)
            
            self.log_message("Server thread stopped")
        except Exception as e:
            self.log_message("Server thread error: " + str(e))
    
    def _handle_client(self, client):
        """Handle communication with a connected client"""
        self.log_message("Client handler started")
        client.settimeout(None)  # No timeout for client socket
        buffer = ''  # Changed from b'' to '' for Python 2
        
        try:
            while self.running:
                try:
                    # Receive data
                    data = client.recv(8192)
                    
                    if not data:
                        # Client disconnected
                        self.log_message("Client disconnected")
                        break
                    
                    # Accumulate data in buffer with explicit encoding/decoding
                    try:
                        # Python 3: data is bytes, decode to string
                        buffer += data.decode('utf-8')
                    except AttributeError:
                        # Python 2: data is already string
                        buffer += data
                    
                    try:
                        # Try to parse command from buffer
                        command = json.loads(buffer)  # Removed decode('utf-8')
                        buffer = ''  # Clear buffer after successful parse
                        
                        self.log_message("Received command: " + str(command.get("type", "unknown")))
                        
                        # Process the command and get response
                        response = self._process_command(command)
                        
                        # Send the response with explicit encoding
                        try:
                            # Python 3: encode string to bytes
                            client.sendall(json.dumps(response).encode('utf-8'))
                        except AttributeError:
                            # Python 2: string is already bytes
                            client.sendall(json.dumps(response))
                    except ValueError:
                        # Incomplete data, wait for more
                        continue
                        
                except Exception as e:
                    self.log_message("Error handling client data: " + str(e))
                    self.log_message(traceback.format_exc())
                    
                    # Send error response if possible
                    error_response = {
                        "status": "error",
                        "message": str(e)
                    }
                    try:
                        # Python 3: encode string to bytes
                        client.sendall(json.dumps(error_response).encode('utf-8'))
                    except AttributeError:
                        # Python 2: string is already bytes
                        client.sendall(json.dumps(error_response))
                    except:
                        # If we can't send the error, the connection is probably dead
                        break
                    
                    # For serious errors, break the loop
                    if not isinstance(e, ValueError):
                        break
        except Exception as e:
            self.log_message("Error in client handler: " + str(e))
        finally:
            try:
                client.close()
            except:
                pass
            self.log_message("Client handler stopped")
    
    def _process_command(self, command):
        """Process a command from the client and return a response"""
        command_type = command.get("type", "")
        params = command.get("params", {})
        
        # Initialize response
        response = {
            "status": "success",
            "result": {}
        }
        
        try:
            # Route the command to the appropriate handler
            if command_type == "get_session_info":
                response["result"] = self._get_session_info()
            elif command_type == "get_track_info":
                track_index = params.get("track_index", 0)
                response["result"] = self._get_track_info(track_index)
            elif command_type == "get_return_track_info":
                return_track_index = params.get("return_track_index", 0)
                response["result"] = self._get_return_track_info(return_track_index)
            elif command_type in ('get_device_parameters', 'set_device_parameter', 'get_clip_notes', 'get_mixer', 'set_mixer', 'get_scenes', 'fire_scene', 'duplicate_clip', 'get_save_capabilities', 'edit_clip', 'edit_track', 'edit_scene', 'create_scene', 'move_clip', 'delete_clip', 'edit_notes', 'get_edit_capabilities', 'get_browser_capabilities'):
                response_queue = queue.Queue()
                def parameter_task():
                    try:
                        response_queue.put({"status": "success", "result": self._device_parameter_command(command_type, params) if command_type in ("get_device_parameters", "set_device_parameter") else self._production_command(command_type, params)})
                    except Exception as e:
                        response_queue.put({"status": "error", "message": str(e)})
                self.schedule_message(1, parameter_task)
                response = response_queue.get(timeout=10.0)
            elif command_type == "load_browser_item":
                response_queue = queue.Queue()

                def prepare_browser_load():
                    try:
                        track_index = params.get("track_index", 0)
                        item_uri = params.get("item_uri", "")

                        if track_index < 0 or track_index >= len(self._song.tracks):
                            raise IndexError("Track index out of range")

                        track = self._song.tracks[track_index]
                        app = self.application()
                        self.log_message(
                            "Preparing browser load request: track_index={0}, item_uri='{1}'".format(
                                track_index, item_uri
                            )
                        )
                        self.log_message("Browser load step: acquired track '{0}'".format(track.name))
                        self.log_message("Browser load step: application browser available={0}".format(
                            hasattr(app, 'browser') and app.browser is not None
                        ))
                        item = self._resolve_browser_item(app.browser, identifier=item_uri)
                        self.log_message("Browser load step: resolved item lookup for '{0}'".format(item_uri))

                        if not item:
                            raise ValueError("Browser item with URI '{0}' not found".format(item_uri))

                        if getattr(item, 'is_folder', False):
                            raise ValueError("Browser item '{0}' is a folder and cannot be loaded".format(
                                getattr(item, 'name', item_uri)))

                        if hasattr(item, 'is_loadable') and not item.is_loadable:
                            raise ValueError("Browser item '{0}' is not loadable".format(
                                getattr(item, 'name', item_uri)))

                        previous_selected_track = self._song.view.selected_track
                        previous_insert_mode = None
                        track_view = getattr(track, 'view', None)
                        if track_view and hasattr(track_view, 'device_insert_mode'):
                            try:
                                previous_insert_mode = track_view.device_insert_mode
                                self.log_message("Browser load step: read previous device_insert_mode={0}".format(
                                    previous_insert_mode
                                ))
                            except Exception:
                                previous_insert_mode = None

                        if hasattr(app.view, 'show_view'):
                            try:
                                self.log_message("Browser load step: showing Detail/DeviceChain")
                                app.view.show_view('Detail/DeviceChain')
                                self.log_message("Browser load step: Detail/DeviceChain shown")
                            except Exception as view_error:
                                self.log_message("Could not show Detail/DeviceChain: {0}".format(str(view_error)))

                        self.log_message("Browser load step: selecting target track")
                        self._song.view.selected_track = track
                        self.log_message("Browser load step: target track selected")

                        if track_view and hasattr(track_view, 'device_insert_mode'):
                            try:
                                self.log_message("Browser load step: forcing device_insert_mode=False")
                                track_view.device_insert_mode = False
                                self.log_message("Browser load step: device_insert_mode forced to False")
                            except Exception as insert_mode_error:
                                self.log_message(
                                    "Could not set device_insert_mode on track '{0}': {1}".format(
                                        track.name, str(insert_mode_error)
                                    )
                                )

                        item_name = getattr(item, 'name', item_uri)
                        item_loadable = getattr(item, 'is_loadable', None)
                        item_folder = getattr(item, 'is_folder', None)
                        self.log_message(
                            "Prepared browser item load: track='{0}', item='{1}', uri='{2}', loadable={3}, folder={4}, previous_track='{5}', previous_insert_mode={6}".format(
                                track.name, item_name, item_uri, item_loadable, item_folder,
                                getattr(previous_selected_track, 'name', 'None'), previous_insert_mode
                            )
                        )

                        def perform_browser_load():
                            try:
                                app.browser.load_item(item)
                                if track_view and hasattr(track_view, 'device_insert_mode') and previous_insert_mode is not None:
                                    try:
                                        track_view.device_insert_mode = previous_insert_mode
                                    except Exception as restore_insert_mode_error:
                                        self.log_message(
                                            "Could not restore device_insert_mode on track '{0}': {1}".format(
                                                track.name, str(restore_insert_mode_error)
                                            )
                                        )

                                if previous_selected_track:
                                    try:
                                        self._song.view.selected_track = previous_selected_track
                                    except Exception as restore_track_error:
                                        self.log_message(
                                            "Could not restore selected track after browser load: {0}".format(
                                                str(restore_track_error)
                                            )
                                        )

                                response_queue.put({
                                    "status": "success",
                                    "result": {
                                        "loaded": True,
                                        "item_name": item_name,
                                        "track_name": track.name,
                                        "uri": item_uri
                                    }
                                })
                            except Exception as e:
                                if track_view and hasattr(track_view, 'device_insert_mode') and previous_insert_mode is not None:
                                    try:
                                        track_view.device_insert_mode = previous_insert_mode
                                    except Exception:
                                        pass
                                if previous_selected_track:
                                    try:
                                        self._song.view.selected_track = previous_selected_track
                                    except Exception:
                                        pass
                                self.log_message("Error in delayed browser load: " + str(e))
                                self.log_message(traceback.format_exc())
                                response_queue.put({"status": "error", "message": str(e)})

                        self.schedule_message(1, perform_browser_load)
                    except Exception as e:
                        self.log_message("Error preparing browser load: " + str(e))
                        self.log_message(traceback.format_exc())
                        response_queue.put({"status": "error", "message": str(e)})

                try:
                    self.schedule_message(0, prepare_browser_load)
                except AssertionError:
                    prepare_browser_load()

                try:
                    task_response = response_queue.get(timeout=15.0)
                    if task_response.get("status") == "error":
                        response["status"] = "error"
                        response["message"] = task_response.get("message", "Unknown error")
                    else:
                        response["result"] = task_response.get("result", {})
                except queue.Empty:
                    response["status"] = "error"
                    response["message"] = "Timeout waiting for browser item load to complete"
            # Commands that modify Live's state should be scheduled on the main thread
            elif command_type in ["create_midi_track", "set_track_name",
                                 "create_clip", "create_audio_clip", "add_notes_to_clip", "set_clip_name",
                                 "set_tempo", "fire_clip", "stop_clip",
                                 "start_playback", "stop_playback",
                                 "ensure_scene_count",
                                 "create_return_track", "set_return_track_name",
                                 "set_track_send_level", "load_return_track_browser_item",
                                 # Arrangement view – must run on the main thread
                                 "switch_to_arrangement_view", "set_current_song_time",
                                 "duplicate_session_clip_to_arrangement"]:
                # Use a thread-safe approach with a response queue
                response_queue = queue.Queue()
                
                # Define a function to execute on the main thread
                def main_thread_task():
                    try:
                        result = None
                        if command_type == "create_midi_track":
                            index = params.get("index", -1)
                            result = self._create_midi_track(index)
                        elif command_type == "set_track_name":
                            track_index = params.get("track_index", 0)
                            name = params.get("name", "")
                            result = self._set_track_name(track_index, name)
                        elif command_type == "create_clip":
                            track_index = params.get("track_index", 0)
                            clip_index = params.get("clip_index", 0)
                            length = params.get("length", 4.0)
                            result = self._create_clip(track_index, clip_index, length)
                        elif command_type == "create_audio_clip":
                            track_index = params.get("track_index", 0)
                            clip_index = params.get("clip_index", 0)
                            path = params.get("path", "")
                            result = self._create_audio_clip(track_index, clip_index, path)
                        elif command_type == "add_notes_to_clip":
                            track_index = params.get("track_index", 0)
                            clip_index = params.get("clip_index", 0)
                            notes = params.get("notes", [])
                            result = self._add_notes_to_clip(track_index, clip_index, notes)
                        elif command_type == "set_clip_name":
                            track_index = params.get("track_index", 0)
                            clip_index = params.get("clip_index", 0)
                            name = params.get("name", "")
                            result = self._set_clip_name(track_index, clip_index, name)
                        elif command_type == "set_tempo":
                            tempo = params.get("tempo", 120.0)
                            result = self._set_tempo(tempo)
                        elif command_type == "fire_clip":
                            track_index = params.get("track_index", 0)
                            clip_index = params.get("clip_index", 0)
                            result = self._fire_clip(track_index, clip_index)
                        elif command_type == "stop_clip":
                            track_index = params.get("track_index", 0)
                            clip_index = params.get("clip_index", 0)
                            result = self._stop_clip(track_index, clip_index)
                        elif command_type == "start_playback":
                            result = self._start_playback()
                        elif command_type == "stop_playback":
                            result = self._stop_playback()
                        elif command_type == "ensure_scene_count":
                            target_count = params.get("target_count", 8)
                            result = self._ensure_scene_count(target_count)
                        elif command_type == "create_return_track":
                            result = self._create_return_track()
                        elif command_type == "set_return_track_name":
                            return_track_index = params.get("return_track_index", 0)
                            name = params.get("name", "")
                            result = self._set_return_track_name(return_track_index, name)
                        elif command_type == "set_track_send_level":
                            track_index = params.get("track_index", 0)
                            send_index = params.get("send_index", 0)
                            level = params.get("level", 0.0)
                            result = self._set_track_send_level(track_index, send_index, level)
                        elif command_type == "load_return_track_browser_item":
                            return_track_index = params.get("return_track_index", 0)
                            item_uri = params.get("item_uri", "")
                            result = self._load_return_track_browser_item(return_track_index, item_uri)
                        elif command_type == "load_instrument_or_effect":
                            track_index = params.get("track_index", 0)
                            uri = params.get("uri", "")
                            result = self._load_instrument_or_effect(track_index, uri)
                        # ── Arrangement view commands ──────────────────────────────
                        elif command_type == "switch_to_arrangement_view":
                            result = self._switch_to_arrangement_view()
                        elif command_type == "set_current_song_time":
                            time_val = params.get("time", 0.0)
                            result = self._set_current_song_time(time_val)
                        elif command_type == "duplicate_session_clip_to_arrangement":
                            track_index = params.get("track_index", 0)
                            clip_index = params.get("clip_index", 0)
                            destination_time = params.get("destination_time", 0.0)
                            result = self._duplicate_session_clip_to_arrangement(
                                track_index, clip_index, destination_time)

                        # Put the result in the queue
                        response_queue.put({"status": "success", "result": result})
                    except Exception as e:
                        self.log_message("Error in main thread task: " + str(e))
                        self.log_message(traceback.format_exc())
                        response_queue.put({"status": "error", "message": str(e)})
                
                # Schedule the task to run on the main thread
                try:
                    self.schedule_message(0, main_thread_task)
                except AssertionError:
                    # If we're already on the main thread, execute directly
                    main_thread_task()
                
                # Wait for the response with a timeout. Some commands (notably
                # create_audio_clip, which decodes/imports the audio file on
                # the main thread) can take longer than the default 10s on
                # larger files — give them more headroom.
                long_running_commands = {"create_audio_clip": 60.0}
                queue_timeout = long_running_commands.get(command_type, 10.0)
                try:
                    task_response = response_queue.get(timeout=queue_timeout)
                    if task_response.get("status") == "error":
                        response["status"] = "error"
                        response["message"] = task_response.get("message", "Unknown error")
                    else:
                        response["result"] = task_response.get("result", {})
                except queue.Empty:
                    response["status"] = "error"
                    response["message"] = "Timeout waiting for operation to complete"
            elif command_type == "get_browser_item":
                uri = params.get("uri", None)
                path = params.get("path", None)
                response["result"] = self._get_browser_item(uri, path)
            elif command_type == "get_browser_categories":
                category_type = params.get("category_type", "all")
                response["result"] = self._get_browser_categories(category_type)
            elif command_type == "get_browser_items":
                path = params.get("path", "")
                item_type = params.get("item_type", "all")
                response["result"] = self._get_browser_items(path, item_type)
            # Add the new browser commands
            elif command_type == "get_browser_tree":
                category_type = params.get("category_type", "all")
                response["result"] = self.get_browser_tree(category_type)
            elif command_type == "get_browser_items_at_path":
                path = params.get("path", "")
                response["result"] = self.get_browser_items_at_path(path)
            # Read-only arrangement command – no main-thread scheduling required
            elif command_type == "get_arrangement_clips":
                track_index = params.get("track_index", 0)
                response["result"] = self._get_arrangement_clips(track_index)
            else:
                response["status"] = "error"
                response["message"] = "Unknown command: " + command_type
        except Exception as e:
            self.log_message("Error processing command: " + str(e))
            self.log_message(traceback.format_exc())
            response["status"] = "error"
            response["message"] = str(e)
        
        return response
    
    # Command implementations
    
    def _device_parameter_command(self, command_type, params):
        import math
        def at(items, index):
            if not isinstance(index, int) or isinstance(index, bool) or not 0 <= index < len(items):
                raise ValueError("Index out of range")
            return items[index]
        track = at(self._song.tracks, params["track_index"])
        device = at(track.devices, params["device_index"])
        for step in params.get("chain_path", []):
            chain = at(device.chains, step[0])
            device = at(chain.devices, step[1])
        def describe(p, i):
            result = {"index": i, "name": p.name, "value": float(p.value),
                      "min": float(p.min), "max": float(p.max),
                      "enabled": bool(p.is_enabled), "quantized": bool(p.is_quantized),
                      "display": str(p)}
            if p.is_quantized:
                try:
                    result["items"] = list(p.value_items)
                except Exception:
                    pass
            return result
        result = {"track": track.name, "device": device.name}
        if command_type == "get_device_parameters":
            if params.get("inspect_capabilities"):
                result["capabilities"] = {label: [n for n in dir(obj) if not n.startswith("_")] for label,obj in [("track",track),("device",device),("song",self._song),("song_view",self._song.view),("parameter",device.parameters[0])]}
            result["parameters"] = [describe(p, i) for i, p in enumerate(device.parameters)]
            return result
        if params["expected_device"] != device.name:
            raise ValueError("Device name mismatch")
        i = params["parameter_index"]
        p = at(device.parameters, i)
        if p.name != params["expected_parameter"]:
            raise ValueError("Parameter name mismatch")
        value = float(params["value"])
        if not math.isfinite(value) or not p.min <= value <= p.max or not p.is_enabled:
            raise ValueError("Invalid or disabled parameter")
        if p.is_quantized and value != int(value):
            raise ValueError("Quantized parameter requires integer")
        result["before"] = describe(p, i)
        p.value = value
        result["after"] = describe(p, i)
        return result

    def _production_command(self, cmd, p):
        import math
        song = self._song
        def at(seq, i):
            if not isinstance(i, int) or not 0 <= i < len(seq):
                raise ValueError("Invalid index")
            return seq[i]
        if cmd == "get_save_capabilities":
            return {k: callable(getattr(song, k, None)) for k in ("save", "save_as", "collect_all_and_save")}
        if cmd == "get_scenes":
            return [{"index": i, "name": s.name} for i,s in enumerate(song.scenes)]
        if cmd == "fire_scene":
            at(song.scenes,p["scene_index"]).fire()
            return {"fired": p["scene_index"]}
        def mixer(t):
            m=t.mixer_device
            return {"name":t.name,"volume":float(m.volume.value),"volume_display":str(m.volume),"pan":float(m.panning.value),"mute":bool(t.mute) if t != song.master_track else False,"solo":bool(t.solo) if t != song.master_track else False,"peak_left":float(getattr(t,"output_meter_left",0)),"peak_right":float(getattr(t,"output_meter_right",0)),"sends":[float(x.value) for x in m.sends]}
        if cmd == "get_mixer":
            return {"tracks":[mixer(t) for t in song.tracks],"returns":[mixer(t) for t in song.return_tracks],"master":mixer(song.master_track)}
        if cmd == "get_browser_capabilities":
            import Live
            app=Live.Application.get_application()
            return {"browser": [n for n in dir(app.browser) if not n.startswith("_")], "colors": [{"name": str(c.name), "uri": str(c.uri), "members": [n for n in dir(c) if not n.startswith("_")], "items": [str(x.name) for x in c.children]} for c in app.browser.colors]}
        if cmd == "get_edit_capabilities":
            clip=next((x.clip for t in song.tracks for x in t.clip_slots if x.has_clip),None)
            return {"song":{k:hasattr(song,k) for k in ("move_track","move_scene","create_scene","clip_trigger_quantization")},"clip":{k:hasattr(clip,k) for k in ("color","launch_quantization","follow_action_enabled","follow_action_a","follow_action_b","follow_action_time","apply_note_modifications")}}
        if cmd == "create_scene":
            song.create_scene(p["index"])
            return {"created":True}
        if cmd == "edit_scene":
            sc=at(song.scenes,p["scene_index"])
            if sc.name != p["expected_name"]: raise ValueError("Scene mismatch")
            obj=sc
            if p["destination_index"] is not None:
                at(song.scenes,p["destination_index"])
                if not callable(getattr(song,"move_scene",None)): raise ValueError("Native scene move unavailable")
                song.move_scene(p["scene_index"],p["destination_index"])
            if p["name"] is not None: obj.name=p["name"]
            if p["color"] is not None: obj.color=p["color"]
            return {"name":obj.name,"color":obj.color}
        t=at(song.tracks,p["track_index"])
        if cmd == "edit_track":
            if t.name != p["expected_name"]: raise ValueError("Track mismatch")
            if p["destination_index"] is not None:
                at(song.tracks,p["destination_index"])
                if not callable(getattr(song,"move_track",None)): raise ValueError("Native track move unavailable")
                song.move_track(p["track_index"],p["destination_index"])
            if p["name"] is not None: t.name=p["name"]
            if p["color"] is not None: t.color=p["color"]
            return {"name":t.name,"color":t.color}
        if cmd == "set_mixer":
            if t.name != p["expected_track"]: raise ValueError("Track mismatch")
            m=t.mixer_device
            field=p["field"]; v=p["value"]
            if field in ("mute","solo"):
                if v not in (0,1): raise ValueError("Expected 0 or 1")
                setattr(t,field,bool(v))
            else:
                x=m.volume if field=="volume" else m.panning if field=="pan" else at(m.sends,p["send_index"]) if field=="send" else None
                if x is None or not math.isfinite(v) or not x.min <= v <= x.max: raise ValueError("Invalid mixer value")
                x.value=v
            return mixer(t)
        slot=at(t.clip_slots,p["clip_index"])
        if not slot.has_clip: raise ValueError("Empty clip")
        if cmd == "duplicate_clip":
            dest=at(t.clip_slots,p["destination_index"])
            if dest.has_clip: raise ValueError("Destination occupied")
            slot.duplicate_clip_to(dest)
            return {"duplicated":True}
        clip=slot.clip
        if cmd in ("edit_clip","move_clip","delete_clip","edit_notes"):
            if clip.name != p["expected_name"]: raise ValueError("Clip mismatch")
        if cmd == "edit_clip":
            fields=p["fields"]
            allowed=("name","color","launch_quantization","follow_action_enabled","follow_action_a","follow_action_b","follow_action_time")
            for k in fields:
                if k not in allowed or not hasattr(clip,k): raise ValueError("Unsupported clip field: "+k)
            for k,v in fields.items(): setattr(clip,k,v)
            return {k:str(getattr(clip,k)) for k in fields}
        if cmd == "move_clip":
            dest=at(t.clip_slots,p["destination_index"])
            if dest.has_clip: raise ValueError("Destination occupied")
            if clip.is_playing or clip.is_recording: raise ValueError("Stop clip first")
            slot.duplicate_clip_to(dest)
            if not dest.has_clip: raise ValueError("Copy not verified; source retained")
            slot.delete_clip()
            return {"moved":True}
        if cmd == "delete_clip":
            if not p["confirm"] or clip.is_playing or clip.is_recording: raise ValueError("Confirmation and stopped clip required")
            slot.delete_clip()
            return {"deleted":True}
        if not clip.is_midi_clip: raise ValueError("Not MIDI")
        notes=clip.get_notes_extended(0,128,0.0,max(clip.length,clip.end_marker,clip.loop_end))
        if cmd == "edit_notes":
            byid={n.note_id:n for n in notes}
            for change in p["changes"]:
                n=byid[change["note_id"]]
                for k,v in change.items():
                    if k=="note_id": continue
                    if k not in ("pitch","start_time","duration","velocity","mute","probability"): raise ValueError("Unsupported note field")
                    if k=="pitch" and not (isinstance(v,int) and 0<=v<=127): raise ValueError("Pitch range")
                    if k=="velocity" and not 1<=v<=127: raise ValueError("Velocity range")
                    if k=="probability" and not 0<=v<=1: raise ValueError("Probability range")
                    if k=="duration" and v<=0: raise ValueError("Duration range")
                    if k=="start_time" and v<0: raise ValueError("Time range")
                    setattr(n,k,v)
            clip.apply_note_modifications(notes)
            return {"edited":len(p["changes"])}
        return {"name":clip.name,"length":clip.length,"loop_start":clip.loop_start,"loop_end":clip.loop_end,"notes":[{"pitch":n.pitch,"start_time":n.start_time,"duration":n.duration,"velocity":n.velocity,"mute":n.mute,"probability":n.probability,"note_id":n.note_id} for n in notes]}

    def _safe_song_property(self, attr, cast, default):
        """Read self._song.<attr> with cast, returning default on common failures.
        Catches only narrow exceptions so genuine bugs still surface."""
        try:
            return cast(getattr(self._song, attr))
        except (AttributeError, TypeError, ValueError):
            return default

    def _get_session_info(self):
        """Get information about the current session"""
        try:
            result = {
                "tempo": self._song.tempo,
                "signature_numerator": self._song.signature_numerator,
                "signature_denominator": self._song.signature_denominator,
                "track_count": len(self._song.tracks),
                "scene_count": len(self._song.scenes),
                "return_track_count": len(self._song.return_tracks),
                "master_track": {
                    "name": "Master",
                    "volume": self._song.master_track.mixer_device.volume.value,
                    "panning": self._song.master_track.mixer_device.panning.value
                },
                # Transport / playback state — lets clients render a live
                # playhead without polling separately. Each property is read
                # via _safe_song_property so an attribute missing on a given
                # Live version falls back to its default rather than breaking
                # the response shape.
                "is_playing":        self._safe_song_property("is_playing",        bool,  False),
                "current_song_time": self._safe_song_property("current_song_time", float, 0.0),
                "song_length":       self._safe_song_property("song_length",       float, 0.0),
                "loop":              self._safe_song_property("loop",              bool,  False),
                "loop_start":        self._safe_song_property("loop_start",        float, 0.0),
                "loop_length":       self._safe_song_property("loop_length",       float, 0.0),
            }
            return result
        except Exception as e:
            self.log_message("Error getting session info: " + str(e))
            raise
    
    def _get_track_info(self, track_index):
        """Get information about a track"""
        try:
            if track_index < 0 or track_index >= len(self._song.tracks):
                raise IndexError("Track index out of range")
            
            track = self._song.tracks[track_index]
            
            # Get clip slots
            clip_slots = []
            for slot_index, slot in enumerate(track.clip_slots):
                clip_info = None
                if slot.has_clip:
                    clip = slot.clip
                    clip_info = {
                        "name": clip.name,
                        "length": clip.length,
                        "is_playing": clip.is_playing,
                        "is_recording": clip.is_recording
                    }
                
                clip_slots.append({
                    "index": slot_index,
                    "has_clip": slot.has_clip,
                    "clip": clip_info
                })
            
            # Get devices
            devices = []
            for device_index, device in enumerate(track.devices):
                devices.append({
                    "index": device_index,
                    "name": device.name,
                    "class_name": device.class_name,
                    "type": self._get_device_type(device)
                })

            sends = []
            for send_index, send in enumerate(track.mixer_device.sends):
                sends.append({
                    "index": send_index,
                    "name": getattr(send, "name", chr(ord('A') + send_index)),
                    "value": send.value
                })
            
            result = {
                "index": track_index,
                "name": track.name,
                "is_audio_track": track.has_audio_input,
                "is_midi_track": track.has_midi_input,
                "mute": track.mute,
                "solo": track.solo,
                "arm": track.arm,
                "volume": track.mixer_device.volume.value,
                "panning": track.mixer_device.panning.value,
                "sends": sends,
                "clip_slots": clip_slots,
                "devices": devices
            }
            return result
        except Exception as e:
            self.log_message("Error getting track info: " + str(e))
            raise

    def _serialize_return_track_info(self, track, return_track_index):
        devices = []
        for device_index, device in enumerate(track.devices):
            devices.append({
                "index": device_index,
                "name": device.name,
                "class_name": device.class_name,
                "type": self._get_device_type(device)
            })

        return {
            "index": return_track_index,
            "name": track.name,
            "mute": track.mute,
            "solo": track.solo,
            "volume": track.mixer_device.volume.value,
            "panning": track.mixer_device.panning.value,
            "devices": devices
        }

    def _get_return_track_info(self, return_track_index):
        try:
            if return_track_index < 0 or return_track_index >= len(self._song.return_tracks):
                raise IndexError("Return track index out of range")

            track = self._song.return_tracks[return_track_index]
            return self._serialize_return_track_info(track, return_track_index)
        except Exception as e:
            self.log_message("Error getting return track info: " + str(e))
            raise
    
    def _create_midi_track(self, index):
        """Create a new MIDI track at the specified index"""
        try:
            # Create the track
            self._song.create_midi_track(index)
            
            # Get the new track
            new_track_index = len(self._song.tracks) - 1 if index == -1 else index
            new_track = self._song.tracks[new_track_index]
            
            result = {
                "index": new_track_index,
                "name": new_track.name
            }
            return result
        except Exception as e:
            self.log_message("Error creating MIDI track: " + str(e))
            raise

    def _create_return_track(self):
        """Create a new return track"""
        try:
            self._song.create_return_track()
            new_index = len(self._song.return_tracks) - 1
            new_track = self._song.return_tracks[new_index]
            return self._serialize_return_track_info(new_track, new_index)
        except Exception as e:
            self.log_message("Error creating return track: " + str(e))
            raise

    def _ensure_scene_count(self, target_count):
        """Ensure the session contains at least target_count scenes."""
        try:
            target = int(target_count)
            if target < 1:
                raise ValueError("target_count must be at least 1")

            while len(self._song.scenes) < target:
                self._song.create_scene(len(self._song.scenes))

            return {
                "scene_count": len(self._song.scenes)
            }
        except Exception as e:
            self.log_message("Error ensuring scene count: " + str(e))
            raise
    
    
    def _set_track_name(self, track_index, name):
        """Set the name of a track"""
        try:
            if track_index < 0 or track_index >= len(self._song.tracks):
                raise IndexError("Track index out of range")
            
            # Set the name
            track = self._song.tracks[track_index]
            track.name = name
            
            result = {
                "name": track.name
            }
            return result
        except Exception as e:
            self.log_message("Error setting track name: " + str(e))
            raise

    def _set_return_track_name(self, return_track_index, name):
        """Set the name of a return track"""
        try:
            if return_track_index < 0 or return_track_index >= len(self._song.return_tracks):
                raise IndexError("Return track index out of range")

            track = self._song.return_tracks[return_track_index]
            track.name = name
            return {"name": track.name}
        except Exception as e:
            self.log_message("Error setting return track name: " + str(e))
            raise

    def _set_track_send_level(self, track_index, send_index, level):
        """Set one send level on a normal track"""
        try:
            if track_index < 0 or track_index >= len(self._song.tracks):
                raise IndexError("Track index out of range")

            track = self._song.tracks[track_index]
            sends = track.mixer_device.sends

            if send_index < 0 or send_index >= len(sends):
                raise IndexError("Send index out of range")

            clamped = max(0.0, min(1.0, float(level)))
            sends[send_index].value = clamped

            return {
                "track_index": track_index,
                "track_name": track.name,
                "send_index": send_index,
                "send_name": getattr(sends[send_index], "name", chr(ord('A') + send_index)),
                "level": sends[send_index].value
            }
        except Exception as e:
            self.log_message("Error setting track send level: " + str(e))
            raise
    
    def _create_clip(self, track_index, clip_index, length):
        """Create a new MIDI clip in the specified track and clip slot"""
        try:
            if track_index < 0 or track_index >= len(self._song.tracks):
                raise IndexError("Track index out of range")
            
            track = self._song.tracks[track_index]
            
            if clip_index < 0 or clip_index >= len(track.clip_slots):
                raise IndexError("Clip index out of range")
            
            clip_slot = track.clip_slots[clip_index]
            
            # Check if the clip slot already has a clip
            if clip_slot.has_clip:
                raise Exception("Clip slot already has a clip")
            
            # Create the clip
            clip_slot.create_clip(length)
            
            result = {
                "name": clip_slot.clip.name,
                "length": clip_slot.clip.length
            }
            return result
        except Exception as e:
            self.log_message("Error creating clip: " + str(e))
            raise

    def _create_audio_clip(self, track_index, clip_index, path):
        """Create an audio clip in the specified audio track clip slot by importing a file.

        Requires Ableton Live 12.0.5 or newer (the underlying
        ClipSlot.create_audio_clip Live API was introduced in 12.0.5 — it is
        not available in earlier 12.0.x releases).
        """
        try:
            if not path:
                raise ValueError("Audio file path is required")

            if not os.path.isabs(path):
                raise ValueError("Audio file path must be absolute (got: %s)" % path)

            if track_index < 0 or track_index >= len(self._song.tracks):
                raise IndexError("Track index out of range")

            track = self._song.tracks[track_index]

            # Must be an audio track. Audio tracks expose audio input; MIDI
            # tracks don't. Reject MIDI / return tracks up front so the caller
            # gets a clear error instead of a Live API exception.
            if getattr(track, "has_midi_input", False) or not getattr(track, "has_audio_input", True):
                raise ValueError("Track %d is not an audio track" % track_index)

            if clip_index < 0 or clip_index >= len(track.clip_slots):
                raise IndexError("Clip index out of range")

            clip_slot = track.clip_slots[clip_index]

            if clip_slot.has_clip:
                raise Exception("Clip slot already has a clip")

            if not hasattr(clip_slot, "create_audio_clip"):
                raise Exception(
                    "ClipSlot.create_audio_clip is unavailable in this Ableton Live "
                    "version. Requires Live 12.0.5 or newer."
                )

            clip_slot.create_audio_clip(path)

            result = {
                "name": clip_slot.clip.name,
                "length": clip_slot.clip.length,
                "is_audio_clip": clip_slot.clip.is_audio_clip
            }
            return result
        except Exception as e:
            self.log_message("Error creating audio clip: " + str(e))
            raise

    def _add_notes_to_clip(self, track_index, clip_index, notes):
        """Add MIDI notes to a clip"""
        try:
            if track_index < 0 or track_index >= len(self._song.tracks):
                raise IndexError("Track index out of range")
            
            track = self._song.tracks[track_index]
            
            if clip_index < 0 or clip_index >= len(track.clip_slots):
                raise IndexError("Clip index out of range")
            
            clip_slot = track.clip_slots[clip_index]
            
            if not clip_slot.has_clip:
                raise Exception("No clip in slot")
            
            clip = clip_slot.clip
            if not getattr(clip, "is_midi_clip", False):
                raise ValueError("Target clip is not a MIDI clip")

            clip_length = max(float(getattr(clip, "length", 0.0)), 0.0)
            
            live_notes = []
            for note in notes:
                pitch = int(note.get("pitch", 60))
                start_time = float(note.get("start_time", 0.0))
                duration = float(note.get("duration", 0.25))
                velocity = int(note.get("velocity", 100))
                mute = bool(note.get("mute", False))

                if pitch < 0 or pitch > 127:
                    raise ValueError("Invalid MIDI pitch: %s" % pitch)
                if velocity < 1 or velocity > 127:
                    raise ValueError("Invalid MIDI velocity: %s" % velocity)
                if duration <= 0.0:
                    raise ValueError("Note duration must be positive")
                if start_time < 0.0:
                    raise ValueError("Note start_time must be non-negative")
                if clip_length > 0.0 and start_time >= clip_length:
                    continue
                if clip_length > 0.0 and start_time + duration > clip_length:
                    duration = max(0.03125, clip_length - start_time)
                
                live_notes.append((pitch, start_time, duration, velocity, mute))

            live_notes.sort(key=lambda item: (item[1], item[0]))

            if hasattr(clip, "deselect_all_notes"):
                clip.deselect_all_notes()

            if hasattr(clip, "remove_notes"):
                clip.remove_notes(0.0, 0, clip_length if clip_length > 0.0 else 9999.0, 128)

            if live_notes:
                if hasattr(clip, "replace_selected_notes"):
                    if hasattr(clip, "select_all_notes"):
                        clip.select_all_notes()
                    clip.replace_selected_notes(tuple(live_notes))
                else:
                    clip.set_notes(tuple(live_notes))

            if hasattr(clip, "deselect_all_notes"):
                clip.deselect_all_notes()
            
            result = {
                "note_count": len(live_notes)
            }
            return result
        except Exception as e:
            self.log_message("Error adding notes to clip: " + str(e))
            raise
    
    def _set_clip_name(self, track_index, clip_index, name):
        """Set the name of a clip"""
        try:
            if track_index < 0 or track_index >= len(self._song.tracks):
                raise IndexError("Track index out of range")
            
            track = self._song.tracks[track_index]
            
            if clip_index < 0 or clip_index >= len(track.clip_slots):
                raise IndexError("Clip index out of range")
            
            clip_slot = track.clip_slots[clip_index]
            
            if not clip_slot.has_clip:
                raise Exception("No clip in slot")
            
            clip = clip_slot.clip
            clip.name = name
            
            result = {
                "name": clip.name
            }
            return result
        except Exception as e:
            self.log_message("Error setting clip name: " + str(e))
            raise
    
    def _set_tempo(self, tempo):
        """Set the tempo of the session"""
        try:
            self._song.tempo = tempo
            
            result = {
                "tempo": self._song.tempo
            }
            return result
        except Exception as e:
            self.log_message("Error setting tempo: " + str(e))
            raise
    
    def _fire_clip(self, track_index, clip_index):
        """Fire a clip"""
        try:
            if track_index < 0 or track_index >= len(self._song.tracks):
                raise IndexError("Track index out of range")
            
            track = self._song.tracks[track_index]
            
            if clip_index < 0 or clip_index >= len(track.clip_slots):
                raise IndexError("Clip index out of range")
            
            clip_slot = track.clip_slots[clip_index]
            
            if not clip_slot.has_clip:
                raise Exception("No clip in slot")
            
            clip_slot.fire()
            
            result = {
                "fired": True
            }
            return result
        except Exception as e:
            self.log_message("Error firing clip: " + str(e))
            raise
    
    def _stop_clip(self, track_index, clip_index):
        """Stop a clip"""
        try:
            if track_index < 0 or track_index >= len(self._song.tracks):
                raise IndexError("Track index out of range")
            
            track = self._song.tracks[track_index]
            
            if clip_index < 0 or clip_index >= len(track.clip_slots):
                raise IndexError("Clip index out of range")
            
            clip_slot = track.clip_slots[clip_index]
            
            clip_slot.stop()
            
            result = {
                "stopped": True
            }
            return result
        except Exception as e:
            self.log_message("Error stopping clip: " + str(e))
            raise
    
    
    def _start_playback(self):
        """Start playing the session"""
        try:
            self._song.start_playing()
            
            result = {
                "playing": self._song.is_playing
            }
            return result
        except Exception as e:
            self.log_message("Error starting playback: " + str(e))
            raise
    
    def _stop_playback(self):
        """Stop playing the session"""
        try:
            self._song.stop_playing()
            
            result = {
                "playing": self._song.is_playing
            }
            return result
        except Exception as e:
            self.log_message("Error stopping playback: " + str(e))
            raise
    
    # ── Arrangement view implementations ──────────────────────────────────────

    def _switch_to_arrangement_view(self):
        """Switch Ableton's main window to the Arrangement view"""
        try:
            self.application().view.show_view("Arranger")
            return {"view": "Arranger"}
        except Exception as e:
            self.log_message("Error switching to arrangement view: " + str(e))
            raise

    def _set_current_song_time(self, time_val):
        """Move the arrangement playhead to a position in beats"""
        try:
            self._song.current_song_time = float(time_val)
            return {"current_song_time": self._song.current_song_time}
        except Exception as e:
            self.log_message("Error setting current song time: " + str(e))
            raise

    def _get_arrangement_clips(self, track_index):
        """Return all clips placed in the Arrangement timeline for a track.

        Each clip dict contains:
          name, start_time, end_time, length, color,
          is_midi_clip, is_audio_clip, is_playing
        """
        try:
            if track_index < 0 or track_index >= len(self._song.tracks):
                raise IndexError("Track index out of range")

            track = self._song.tracks[track_index]
            clips = []

            # track.arrangement_clips is available in Live 11 / 12
            for clip in track.arrangement_clips:
                clips.append({
                    "name": clip.name,
                    "start_time": clip.start_time,
                    "end_time": clip.end_time,
                    "length": clip.length,
                    "color": clip.color,
                    "is_midi_clip": clip.is_midi_clip,
                    "is_audio_clip": clip.is_audio_clip,
                    "is_playing": clip.is_playing
                })

            return {
                "track_index": track_index,
                "track_name": track.name,
                "clip_count": len(clips),
                "clips": clips
            }
        except Exception as e:
            self.log_message("Error getting arrangement clips: " + str(e))
            raise

    def _duplicate_session_clip_to_arrangement(self, track_index, clip_index, destination_time):
        """Copy a Session-view clip into the Arrangement timeline.

        Uses the real Live API:
          track.duplicate_clip_to_arrangement(clip, destination_time)

        Available in Live 11 / 12.  destination_time is in beats from the
        start of the arrangement.
        """
        try:
            if track_index < 0 or track_index >= len(self._song.tracks):
                raise IndexError("Track index out of range")

            track = self._song.tracks[track_index]

            if clip_index < 0 or clip_index >= len(track.clip_slots):
                raise IndexError("Clip slot index out of range")

            clip_slot = track.clip_slots[clip_index]

            if not clip_slot.has_clip:
                raise Exception(
                    "No clip in slot " + str(clip_index) +
                    " on track " + str(track_index)
                )

            clip = clip_slot.clip

            # Duplicate to arrangement at the requested beat position
            track.duplicate_clip_to_arrangement(clip, float(destination_time))

            return {
                "success": True,
                "track_index": track_index,
                "track_name": track.name,
                "clip_name": clip.name,
                "destination_time": destination_time
            }
        except Exception as e:
            self.log_message("Error duplicating clip to arrangement: " + str(e))
            raise

    # ── Browser implementations ───────────────────────────────────────────────

    def _get_browser_item(self, uri, path):
        """Get a browser item by URI or path"""
        try:
            # Access the application's browser instance instead of creating a new one
            app = self.application()
            if not app:
                raise RuntimeError("Could not access Live application")
                
            result = {
                "uri": uri,
                "path": path,
                "found": False
            }
            
            item = None
            if uri or path:
                item = self._resolve_browser_item(app.browser, identifier=uri, path=path)

            if item:
                result["found"] = True
                result["item"] = self._serialize_browser_item(item)
            
            return result
        except Exception as e:
            self.log_message("Error getting browser item: " + str(e))
            self.log_message(traceback.format_exc())
            raise   
    
    
    
    def _load_browser_item(self, track_index, item_uri):
        """Load a browser item onto a track by its URI"""
        try:
            if track_index < 0 or track_index >= len(self._song.tracks):
                raise IndexError("Track index out of range")
            
            track = self._song.tracks[track_index]
            
            # Access the application's browser instance instead of creating a new one
            app = self.application()
            
            # Resolve the browser item conservatively. Passing a folder/root/non-loadable
            # browser item to Live's native load_item() can hard-assert and crash Live.
            item = self._resolve_browser_item(app.browser, identifier=item_uri)
            
            if not item:
                raise ValueError("Browser item with URI '{0}' not found".format(item_uri))

            if getattr(item, 'is_folder', False):
                raise ValueError("Browser item '{0}' is a folder and cannot be loaded".format(
                    getattr(item, 'name', item_uri)))

            if hasattr(item, 'is_loadable') and not item.is_loadable:
                raise ValueError("Browser item '{0}' is not loadable".format(
                    getattr(item, 'name', item_uri)))
            
            # Select the track
            self._song.view.selected_track = track
            
            # Load the item
            app.browser.load_item(item)
            
            result = {
                "loaded": True,
                "item_name": item.name,
                "track_name": track.name,
                "uri": item_uri
            }
            return result
        except Exception as e:
            self.log_message("Error loading browser item: {0}".format(str(e)))
            self.log_message(traceback.format_exc())
            raise

    def _load_return_track_browser_item(self, return_track_index, item_uri):
        """Load a browser item onto a return track by its URI"""
        try:
            if return_track_index < 0 or return_track_index >= len(self._song.return_tracks):
                raise IndexError("Return track index out of range")

            track = self._song.return_tracks[return_track_index]
            app = self.application()
            item = self._resolve_browser_item(app.browser, identifier=item_uri)

            if not item:
                raise ValueError("Browser item with URI '{0}' not found".format(item_uri))

            if getattr(item, 'is_folder', False):
                raise ValueError("Browser item '{0}' is a folder and cannot be loaded".format(
                    getattr(item, 'name', item_uri)))

            if hasattr(item, 'is_loadable') and not item.is_loadable:
                raise ValueError("Browser item '{0}' is not loadable".format(
                    getattr(item, 'name', item_uri)))

            if hasattr(app.view, 'show_view'):
                try:
                    app.view.show_view('Detail/DeviceChain')
                except Exception:
                    pass

            previous_selected_track = self._song.view.selected_track
            self._song.view.selected_track = track

            app.browser.load_item(item)

            if previous_selected_track:
                try:
                    self._song.view.selected_track = previous_selected_track
                except Exception:
                    pass

            return {
                "loaded": True,
                "item_name": getattr(item, 'name', item_uri),
                "return_track_name": track.name,
                "devices": [device.name for device in track.devices]
            }
        except Exception as e:
            self.log_message("Error loading browser item on return track: {0}".format(str(e)))
            self.log_message(traceback.format_exc())
            raise

    def _normalize_browser_category_name(self, name):
        """Map user/query/browser labels to the browser root attribute names."""
        if not isinstance(name, (bytes, str)):
            return ""

        normalized = name.strip().lower().replace("\\", "/")
        normalized = normalized.replace("-", " ").replace("_", " ")
        normalized = " ".join(normalized.split())

        aliases = {
            "instrument": "instruments",
            "instruments": "instruments",
            "sound": "sounds",
            "sounds": "sounds",
            "drum": "drums",
            "drums": "drums",
            "audio effect": "audio_effects",
            "audio effects": "audio_effects",
            "midi effect": "midi_effects",
            "midi effects": "midi_effects",
            "plugin": "plugins",
            "plugins": "plugins",
            "max for live": "max_for_live",
            "maxforlive": "max_for_live",
            "m4l": "max_for_live",
            "user library": "user_library",
            "packs": "packs",
            "pack": "packs",
            "sample": "samples",
            "samples": "samples",
        }
        return aliases.get(normalized, normalized.replace(" ", "_"))

    def _get_browser_roots(self, browser):
        roots = []
        for attr in (
            'instruments', 'sounds', 'drums', 'audio_effects', 'midi_effects',
            'plugins', 'max_for_live', 'user_library', 'packs', 'samples'
        ):
            if hasattr(browser, attr):
                try:
                    roots.append((attr, getattr(browser, attr)))
                except (AttributeError, RuntimeError) as e:
                    self.log_message("Could not access browser.{0}: {1}".format(attr, str(e)))
        return roots

    def _iter_browser_children(self, item):
        try:
            children = getattr(item, 'children', None)
            if children:
                return list(children)
        except Exception as e:
            self.log_message("Error reading browser children: {0}".format(str(e)))
        return []

    def _serialize_browser_item(self, item, depth=0, max_depth=0):
        if not item:
            return None

        result = {
            "name": item.name if hasattr(item, 'name') else "Unknown",
            "is_folder": bool(self._iter_browser_children(item)),
            "is_device": hasattr(item, 'is_device') and item.is_device,
            "is_loadable": hasattr(item, 'is_loadable') and item.is_loadable,
            "uri": item.uri if hasattr(item, 'uri') else None,
            "children": []
        }

        if depth < max_depth:
            for child in self._iter_browser_children(item):
                child_info = self._serialize_browser_item(child, depth + 1, max_depth)
                if child_info:
                    result["children"].append(child_info)

        return result

    def _find_child_by_name(self, item, name):
        lowered = name.lower()
        for child in self._iter_browser_children(item):
            child_name = getattr(child, 'name', None)
            if child_name and child_name.lower() == lowered:
                return child
        return None

    def _find_descendant_by_name(self, item, name, max_depth=10, current_depth=0):
        if current_depth >= max_depth:
            return None

        lowered = name.lower()
        for child in self._iter_browser_children(item):
            child_name = getattr(child, 'name', None)
            if child_name and child_name.lower() == lowered:
                return child

        for child in self._iter_browser_children(item):
            found = self._find_descendant_by_name(child, name, max_depth, current_depth + 1)
            if found:
                return found

        return None

    def _resolve_browser_path(self, browser, path):
        path_parts = [part.strip() for part in path.split("/") if part.strip()]
        if not path_parts:
            raise ValueError("Invalid browser path")

        root_name = self._normalize_browser_category_name(path_parts[0])
        root_map = dict(self._get_browser_roots(browser))
        current_item = root_map.get(root_name)
        if current_item is None:
            raise ValueError("Unknown browser category '{0}'".format(path_parts[0]))

        for part in path_parts[1:]:
            current_item = self._find_child_by_name(current_item, part)
            if current_item is None:
                raise ValueError("Browser path '{0}' not found".format(path))

        return current_item

    def _resolve_query_browser_item(self, browser, identifier):
        if not isinstance(identifier, (bytes, str)) or not identifier.startswith("query:"):
            return None

        query = identifier[len("query:"):]
        category_hint = None
        search_terms = []

        if "#" in query:
            category_hint, query = query.split("#", 1)

        for separator in (":", "/"):
            if separator in query:
                search_terms = [part.strip() for part in query.split(separator) if part.strip()]
                break
        if not search_terms:
            search_terms = [query.strip()] if query.strip() else []

        if not search_terms:
            return None

        target_root = self._normalize_browser_category_name(category_hint) if category_hint else None
        roots = self._get_browser_roots(browser)

        if target_root:
            preferred = [(attr, item) for (attr, item) in roots if attr == target_root]
            fallback = [(attr, item) for (attr, item) in roots if attr != target_root]
            roots = preferred + fallback

        for attr, root in roots:
            if target_root and attr != target_root:
                continue

            current_item = root
            matched_chain = True
            for part in search_terms:
                next_item = self._find_child_by_name(current_item, part)
                if next_item is None:
                    matched_chain = False
                    break
                current_item = next_item

            if matched_chain and hasattr(current_item, 'is_loadable') and current_item.is_loadable:
                return current_item

            fallback_item = self._find_descendant_by_name(root, search_terms[-1])
            if fallback_item and hasattr(fallback_item, 'is_loadable') and fallback_item.is_loadable:
                return fallback_item

        return None

    def _find_browser_item_by_name(self, browser, name):
        stripped = name.strip()
        if not stripped:
            return None

        root_map = dict(self._get_browser_roots(browser))
        preferred_roots = self._get_preferred_roots_for_name(stripped, root_map)

        for attr in preferred_roots:
            root = root_map.get(attr)
            if not root:
                continue

            item = self._find_child_by_name(root, stripped)
            if item and hasattr(item, 'is_loadable') and item.is_loadable:
                return item

        # Fall back to a shallow recursive walk in the most relevant roots
        # only. Full browser walks have proven unstable on some Live 12.1.1
        # Windows setups.
        for attr in preferred_roots:
            root = root_map.get(attr)
            if not root:
                continue

            item = self._find_descendant_by_name(root, stripped, max_depth=3)
            if item and hasattr(item, 'is_loadable') and item.is_loadable:
                return item

        return None

    def _looks_like_browser_uri(self, identifier):
        if not isinstance(identifier, (bytes, str)):
            return False

        lowered = identifier.strip().lower()
        if not lowered:
            return False

        return (
            lowered.startswith("query:") or
            lowered.startswith("file:") or
            lowered.startswith("ableton.") or
            "fileid_" in lowered or
            ("%20" in lowered) or
            ("#" in lowered)
        )

    def _get_preferred_roots_for_name(self, name, root_map):
        lowered = name.lower()

        if lowered.endswith(".adg"):
            preferred = ["drums", "sounds", "instruments", "user_library", "packs"]
        elif lowered.endswith(".adv"):
            preferred = ["audio_effects", "midi_effects", "instruments", "sounds", "user_library", "packs"]
        elif lowered.endswith(".amxd"):
            preferred = ["max_for_live", "user_library", "packs"]
        elif "drum rack" in lowered or "kit" in lowered:
            preferred = ["drums", "sounds", "instruments", "user_library", "packs"]
        else:
            preferred = list(root_map.keys())

        remainder = [attr for attr in root_map.keys() if attr not in preferred]
        return [attr for attr in preferred if attr in root_map] + remainder

    def _resolve_browser_item(self, browser, identifier=None, path=None):
        if identifier:
            if identifier.startswith("query:"):
                item = self._resolve_query_browser_item(browser, identifier)
                if item:
                    return item

            if "/" in identifier and not identifier.startswith("query:"):
                try:
                    return self._resolve_browser_path(browser, identifier)
                except Exception:
                    pass

            if self._looks_like_browser_uri(identifier):
                item = self._find_browser_item_by_uri(browser, identifier)
                if item:
                    return item

            item = self._find_browser_item_by_name(browser, identifier)
            if item:
                return item

        if path:
            return self._resolve_browser_path(browser, path)

        raise ValueError("Browser item '{0}' not found".format(identifier or path or ""))
    
    # Substring markers that point a URI at a likely root. If no marker
    # matches we fall back to the default order, so this is purely an
    # optimisation — never a correctness change.
    _URI_ROOT_HINTS = (
        ('plugins',       ('vst:', 'vst3:', 'au:', 'query:plugins', 'plugin#')),
        ('max_for_live',  ('max for live', 'maxforlive', 'm4l', 'query:max')),
        ('user_library',  ('user library', 'userlibrary', 'query:user library', 'query:user-library')),
        ('packs',         ('query:packs', '/packs/')),
        ('samples',       ('query:samples', 'sample:', '/samples/')),
        ('drums',         ('query:drums', '/drums/')),
        ('instruments',   ('query:instruments', '/instruments/')),
        ('sounds',        ('query:sounds', '/sounds/')),
        ('audio_effects', ('query:audio effects', 'audioeffects', '/audio_effects/')),
        ('midi_effects',  ('query:midi effects', 'midieffects', '/midi_effects/')),
    )

    def _order_roots_by_uri(self, roots, uri):
        """Reorder ``roots`` so the URI's likely root is walked first."""
        if not isinstance(uri, (bytes, str)) or not uri:
            return roots
        lowered = uri.lower()
        for attr, markers in self._URI_ROOT_HINTS:
            if any(m in lowered for m in markers):
                head = [(a, r) for (a, r) in roots if a == attr]
                tail = [(a, r) for (a, r) in roots if a != attr]
                return head + tail
        return roots

    def _find_browser_item_by_uri(self, browser_or_item, uri, max_depth=10, current_depth=0):
        """Find a browser item by its URI.

        Top-level lookups are memoised on ``self._uri_cache`` so repeated
        loads of the same URI don't re-walk the entire browser tree.
        """
        if current_depth == 0:
            cache = getattr(self, '_uri_cache', None)
            if cache is None:
                self._uri_cache = cache = {}
            if uri in cache:
                return cache[uri]
            result = self._walk_browser_for_uri(browser_or_item, uri, max_depth, 0)
            if result is not None:
                cache[uri] = result
            return result
        return self._walk_browser_for_uri(browser_or_item, uri, max_depth, current_depth)

    def _walk_browser_for_uri(self, browser_or_item, uri, max_depth, current_depth):
        """Recursive walk used by :py:meth:`_find_browser_item_by_uri`."""
        try:
            # Check if this is the item we're looking for
            if hasattr(browser_or_item, 'uri') and browser_or_item.uri == uri:
                return browser_or_item

            # Stop recursion if we've reached max depth
            if current_depth >= max_depth:
                return None

            # Check if this is a browser with root categories
            if hasattr(browser_or_item, 'instruments'):
                roots = [
                    ('instruments', browser_or_item.instruments),
                    ('sounds', browser_or_item.sounds),
                    ('drums', browser_or_item.drums),
                    ('audio_effects', browser_or_item.audio_effects),
                    ('midi_effects', browser_or_item.midi_effects),
                ]
                for extra_attr in ('plugins', 'max_for_live', 'user_library', 'packs', 'samples'):
                    if hasattr(browser_or_item, extra_attr):
                        try:
                            roots.append((extra_attr, getattr(browser_or_item, extra_attr)))
                        except (AttributeError, RuntimeError) as e:
                            self.log_message("Could not access browser.{0}: {1}".format(extra_attr, str(e)))

                for _attr, category in self._order_roots_by_uri(roots, uri):
                    item = self._find_browser_item_by_uri(category, uri, max_depth, current_depth + 1)
                    if item:
                        return item

                return None

            # Check if this item has children
            if hasattr(browser_or_item, 'children') and browser_or_item.children:
                for child in browser_or_item.children:
                    item = self._find_browser_item_by_uri(child, uri, max_depth, current_depth + 1)
                    if item:
                        return item

            return None
        except Exception as e:
            self.log_message("Error finding browser item by URI: {0}".format(str(e)))
            return None
    
    # Helper methods
    
    def _get_device_type(self, device):
        """Get the type of a device"""
        try:
            # Simple heuristic - in a real implementation you'd look at the device class
            if device.can_have_drum_pads:
                return "drum_machine"
            elif device.can_have_chains:
                return "rack"
            elif "instrument" in device.class_display_name.lower():
                return "instrument"
            elif "audio_effect" in device.class_name.lower():
                return "audio_effect"
            elif "midi_effect" in device.class_name.lower():
                return "midi_effect"
            else:
                return "unknown"
        except:
            return "unknown"
    
    def get_browser_tree(self, category_type="all"):
        """
        Get a simplified tree of browser categories.
        
        Args:
            category_type: Type of categories to get ('all', 'instruments', 'sounds', etc.)
            
        Returns:
            Dictionary with the browser tree structure
        """
        try:
            # Access the application's browser instance instead of creating a new one
            app = self.application()
            if not app:
                raise RuntimeError("Could not access Live application")
                
            # Check if browser is available
            if not hasattr(app, 'browser') or app.browser is None:
                raise RuntimeError("Browser is not available in the Live application")
            
            # Log available browser attributes to help diagnose issues
            browser_attrs = [attr for attr, _item in self._get_browser_roots(app.browser)]
            self.log_message("Available browser attributes: {0}".format(browser_attrs))
            
            result = {
                "type": category_type,
                "categories": [],
                "available_categories": browser_attrs
            }
            
            # Helper function to process a browser item and its children
            def process_item(item, depth=0):
                max_depth = 2
                return self._serialize_browser_item(item, depth, max_depth)
            
            # Process based on category type and available attributes
            if (category_type == "all" or category_type == "instruments") and hasattr(app.browser, 'instruments'):
                try:
                    instruments = process_item(app.browser.instruments)
                    if instruments:
                        instruments["name"] = "Instruments"  # Ensure consistent naming
                        result["categories"].append(instruments)
                except Exception as e:
                    self.log_message("Error processing instruments: {0}".format(str(e)))
            
            if (category_type == "all" or category_type == "sounds") and hasattr(app.browser, 'sounds'):
                try:
                    sounds = process_item(app.browser.sounds)
                    if sounds:
                        sounds["name"] = "Sounds"  # Ensure consistent naming
                        result["categories"].append(sounds)
                except Exception as e:
                    self.log_message("Error processing sounds: {0}".format(str(e)))
            
            if (category_type == "all" or category_type == "drums") and hasattr(app.browser, 'drums'):
                try:
                    drums = process_item(app.browser.drums)
                    if drums:
                        drums["name"] = "Drums"  # Ensure consistent naming
                        result["categories"].append(drums)
                except Exception as e:
                    self.log_message("Error processing drums: {0}".format(str(e)))
            
            if (category_type == "all" or category_type == "audio_effects") and hasattr(app.browser, 'audio_effects'):
                try:
                    audio_effects = process_item(app.browser.audio_effects)
                    if audio_effects:
                        audio_effects["name"] = "Audio Effects"  # Ensure consistent naming
                        result["categories"].append(audio_effects)
                except Exception as e:
                    self.log_message("Error processing audio_effects: {0}".format(str(e)))
            
            if (category_type == "all" or category_type == "midi_effects") and hasattr(app.browser, 'midi_effects'):
                try:
                    midi_effects = process_item(app.browser.midi_effects)
                    if midi_effects:
                        midi_effects["name"] = "MIDI Effects"
                        result["categories"].append(midi_effects)
                except Exception as e:
                    self.log_message("Error processing midi_effects: {0}".format(str(e)))
            
            # Try to process other potentially available categories
            for attr in browser_attrs:
                if attr not in ['instruments', 'sounds', 'drums', 'audio_effects', 'midi_effects'] and \
                   (category_type == "all" or category_type == attr):
                    try:
                        item = getattr(app.browser, attr)
                        if hasattr(item, 'children') or hasattr(item, 'name'):
                            category = process_item(item)
                            if category:
                                category["name"] = attr.capitalize()
                                result["categories"].append(category)
                    except Exception as e:
                        self.log_message("Error processing {0}: {1}".format(attr, str(e)))
            
            self.log_message("Browser tree generated for {0} with {1} root categories".format(
                category_type, len(result['categories'])))
            return result
            
        except Exception as e:
            self.log_message("Error getting browser tree: {0}".format(str(e)))
            self.log_message(traceback.format_exc())
            raise
    
    def get_browser_items_at_path(self, path):
        """
        Get browser items at a specific path.
        
        Args:
            path: Path in the format "category/folder/subfolder"
                 where category is one of: instruments, sounds, drums, audio_effects, midi_effects
                 or any other available browser category
                 
        Returns:
            Dictionary with items at the specified path
        """
        try:
            # Access the application's browser instance instead of creating a new one
            app = self.application()
            if not app:
                raise RuntimeError("Could not access Live application")
                
            # Check if browser is available
            if not hasattr(app, 'browser') or app.browser is None:
                raise RuntimeError("Browser is not available in the Live application")
            
            # Log available browser attributes to help diagnose issues
            browser_attrs = [attr for attr, _item in self._get_browser_roots(app.browser)]
            self.log_message("Available browser attributes: {0}".format(browser_attrs))
                
            try:
                current_item = self._resolve_browser_path(app.browser, path)
            except Exception as e:
                return {
                    "path": path,
                    "error": str(e),
                    "available_categories": browser_attrs,
                    "items": []
                }
            
            # Get items at the current path
            items = []
            for child in self._iter_browser_children(current_item):
                item_info = {
                    "name": child.name if hasattr(child, 'name') else "Unknown",
                    "is_folder": bool(self._iter_browser_children(child)),
                    "is_device": hasattr(child, 'is_device') and child.is_device,
                    "is_loadable": hasattr(child, 'is_loadable') and child.is_loadable,
                    "uri": child.uri if hasattr(child, 'uri') else None
                }
                items.append(item_info)
            
            result = {
                "path": path,
                "name": current_item.name if hasattr(current_item, 'name') else "Unknown",
                "uri": current_item.uri if hasattr(current_item, 'uri') else None,
                "is_folder": bool(self._iter_browser_children(current_item)),
                "is_device": hasattr(current_item, 'is_device') and current_item.is_device,
                "is_loadable": hasattr(current_item, 'is_loadable') and current_item.is_loadable,
                "items": items
            }
            
            self.log_message("Retrieved {0} items at path: {1}".format(len(items), path))
            return result
            
        except Exception as e:
            self.log_message("Error getting browser items at path: {0}".format(str(e)))
            self.log_message(traceback.format_exc())
            raise
