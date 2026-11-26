"""Print the Nth fenced code block (1-based) of a task brief. Dev helper for plan execution."""
import re, sys
text = open(sys.argv[1]).read()
blocks = re.findall(r"```(?:python)?\n(.*?)```", text, flags=re.S)
print(blocks[int(sys.argv[2]) - 1], end="")
