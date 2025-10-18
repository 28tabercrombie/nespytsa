from logging import DEBUG
import engine
import json
import pygame
import random
import sys

DEBUG = False

HELP_MSG = """Available Commands:
exit | quit
help | h
return | back
listconfig | lc
setstring | sets | ss <key> <val>
setint | set | si <key> <val>
setfloat | setf | sf <key> <val>
setbool | setb | sb <key> <val>
memset | ms <addr> <val>
memread | mr <addr>
"""

pygame.display.set_caption("NES Emulator")

with open("config.json") as f:
	config = json.load(f)

if DEBUG:
	with open("log.txt", "w") as f:
		pass
	

if len(sys.argv) == 2:
	cart_name = sys.argv[1]
elif "cart" in config:
	cart_name = config["cart"]
else:
	print("No cart specified, defaulting to mario.nes")
	cart_name = "carts/mario.nes"

print("Loading cart: " + cart_name)

nes_core = engine.Core()

cart = engine.Cart(cart_name)
cart.write_enable = config.get("write_enable", False)
controller = engine.Controller()
nes_core.attach_controller(controller)
nes_core.attach_cart(cart)

keep_running = True
saves = [engine.Save() for i in range(10)]

def button_state(keys):
	return (
		keys[pygame.K_s]         << 0 |
		keys[pygame.K_a]         << 1 |
		keys[pygame.K_q]         << 2 |
		keys[pygame.K_w]         << 3 |
		keys[pygame.K_UP]        << 4 |
		keys[pygame.K_DOWN]    << 5 |
		keys[pygame.K_LEFT]    << 6 |
		keys[pygame.K_RIGHT] << 7
	)


def command_line():
	output = ""
	while True:
		command = nes_core.input_prompt(f"{output}\n> ")
		command = command.split()
		if not command:
			return
		output = ""
		match command[0]:
			case "exit" | "quit" | "q":
				exit()
			case "return" | "back":
				return
			case "help" | "h":
				output = HELP_MSG
			case "setstring" | "sets" | "ss":
				config[command[1]] = command[2]
			case "setint" | "set" | "si":
				config[command[1]] = int(command[2])
			case "setfloat" | "setf" | "sf":
				config[command[1]] = float(command[2])
			case "setbool" | "setb" | "sb":
				config[command[1]] = bool(command[2])
			case "memset":
				addr = int(command[1], 16)
				val = int(command[2], 16)
				nes_core.bus.mem_write(addr, val)
			case "memread":
				addr = int(command[1], 16)
				val = nes_core.bus.mem_read(addr)
				output = f"0x{addr:04x}: 0x{val:02x}"
			case "listconfig" | "lc":
				for key, value in config.items():
					output += f"{key}: {value}\n"
			case _:
				output = f"Unknown command: {command[0]}"
		nes_core.frame.render(nes_core.ppu, new_frame=True)
		nes_core.frame.update(nes_core.ppu)


def frame_interrupt():
	global keep_running

	keys = pygame.key.get_pressed()


	for event in pygame.event.get():
		if event.type == pygame.QUIT:
			nes_core.cpu.killed = True
			keep_running = False
		if event.type == pygame.KEYDOWN:
			match event.key:
				case pygame.K_ESCAPE:
					exit()
				case pygame.K_h:
					# help menu
					nes_core.display_message(HELP_MSG, duration=1000)
				case pygame.K_SEMICOLON:
					command_line()
				case pygame.K_k:
					nes_core.cpu.killed = True
				case pygame.K_j:
					nes_core.cpu.killed = False
				case pygame.K_r:
					nes_core.cpu.reset()
				case pygame.K_o:
					with open("average_opcode_time.txt", "w") as f:
						for s in nes_core.cpu.calc_op_average():
							f.write(s + "\n")
				case pygame.K_l:
					cart = engine.Cart(nes_core.input_prompt("cart path: "))
					nes_core.detach_cart()
					nes_core.attach_cart(cart)
					nes_core.bus.mem_write(addr, val)
				case pygame.K_n:
					try:
						addr = int(nes_core.input_prompt("address (0xXXXX): "), 16)
						val = int(nes_core.input_prompt("value (0xXX): "), 16)
						nes_core.bus.mem_write(addr, val)
					except Exception as e:
						nes_core.display_message("Invalid input", duration=2)
				case pygame.K_1:
					if keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]:
						saves[0].save(nes_core)
					else:
						saves[0].load(nes_core)

			
	
	if keys[pygame.K_m]:
		for i in range(config.get("corrupt_amount", 100)):
			addr = random.randint(0, 0xffff + 2048 + 256)
			val = random.randint(0, 0xff)
			if addr < 0x10000:
				nes_core.bus.mem_write(addr, val)
			elif addr < 0x10000 + 2048:
				nes_core.ppu.vram[addr - 0x10000] = val
			else:
				nes_core.ppu.oam_data[addr - 0x10000 - 2048] = val

	nes_core.controllers[0].buttons = button_state(keys)

	print(f"fps: {round(nes_core.fps, 2)}\r", end="")

	

nes_core.interrupt = frame_interrupt


nes_core.reset()

while keep_running:
	nes_core.run_without_reset()
	frame_interrupt()
	nes_core.reset()
	# nes_core.cpu.save_log()
	# nes_core.cpu.dump()
