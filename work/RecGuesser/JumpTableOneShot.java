//@category Import
//@runtime Java
// Applies the located jump tables in one shot:
//   --tables <jump_tables.csv> [--dry-run]     (site,base,kind,entries,targets; made by
//                                               find_jump_tables.py from the edge recordings)
// For every site: a function is created at it if none contains it, the jump instruction gets
// a DATA reference to the table base, each table entry's old data definition is cleared and
// the entry is typed (32-bit pointer, or 16-bit word with a DATA reference to base+offset).
// No manual per-entry cleanup, no picking the offset form, no pre-made functions needed.

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;

import ghidra.app.cmd.function.CreateFunctionCmd;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.data.PointerDataType;
import ghidra.program.model.data.WordDataType;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.pcode.JumpTable;
import ghidra.program.model.symbol.RefType;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.SourceType;

public class JumpTableOneShot extends GhidraScript {
	private final List<long[]> tables = new ArrayList<>();  // site, base, kind, entries
	private boolean dryRun;

	@Override
	protected void run() throws Exception {
		parseArguments(getScriptArgs());
		if (tables.isEmpty()) {
			throw new IllegalArgumentException("no csv specified (--tables)");
		}
		println("Program: " + currentProgram.getDomainFile().getPathname());
		int usable = 0;
		for (long[] t : tables) {
			Address site = toAddr(t[0]);
			if (currentProgram.getMemory().getBlock(site) == null
				|| currentProgram.getListing().getInstructionAt(site) == null) {
				continue;
			}
			usable++;
		}
		println("tables: " + tables.size() + " (site has instruction: " + usable + ")"
			+ (dryRun ? "  [dry run]" : ""));
		if (dryRun) {
			return;
		}

		int tx = currentProgram.startTransaction("One-shot jump tables");
		boolean commit = false;
		try {
			int sitesDone = 0, entries = 0, madeFunction = 0, failed = 0, registered = 0;
			for (long[] t : tables) {
				monitor.checkCanceled();
				Address site = toAddr(t[0]);
				Address base = toAddr(t[1]);
				boolean longs = t[2] == 1;
				int count = (int) t[3];
				int step = longs ? 4 : 2;
				Instruction instr = currentProgram.getListing().getInstructionAt(site);
				if (instr == null) {
					continue;
				}
				if (currentProgram.getFunctionManager().getFunctionContaining(site) == null) {
					Function f = createFunction(site, String.format("sub_%06x", t[0]));
					if (f != null) {
						madeFunction++;
					}
				}
				currentProgram.getReferenceManager().addMemoryReference(site, base,
					RefType.DATA, SourceType.IMPORTED, 0);
				java.util.ArrayList<Address> dests = new java.util.ArrayList<>();
				for (int i = 0; i < count; i++) {
					long a = t[1] + (long) i * step;
					Address at = toAddr(a);
					if (currentProgram.getMemory().getBlock(at) == null) {
						failed++;
						break;
					}
					currentProgram.getListing().clearCodeUnits(at, toAddr(a + step), false);
					long target;
					if (longs) {
						createData(at, new PointerDataType());
						target = currentProgram.getMemory().getInt(at) & 0xffffffffL;
					}
					else {
						createData(at, new WordDataType());
						int offset = currentProgram.getMemory().getShort(at) & 0xffff;
						if (offset >= 0x8000) {
							offset -= 0x10000;
						}
						target = t[1] + offset;
						currentProgram.getReferenceManager().addMemoryReference(at,
							toAddr(target), RefType.DATA, SourceType.IMPORTED, 0);
					}
					dests.add(toAddr(target));
					entries++;
				}
				// the registration: what makes the listing render the switch (underline,
				// double-click, the auto 'switch' label) -- same as SwitchOverrideByOffsetData
				Function function = currentProgram.getFunctionManager().getFunctionContaining(site);
				if (function != null && !dests.isEmpty()) {
					for (Reference ref : instr.getReferencesFrom()) {
						if (ref.getReferenceType() == RefType.COMPUTED_JUMP) {
							currentProgram.getReferenceManager().delete(ref);
						}
					}
					for (Address d : dests) {
						instr.addOperandReference(0, d, RefType.COMPUTED_JUMP,
							SourceType.USER_DEFINED);
					}
					new JumpTable(site, dests, true).writeOverride(function);
					CreateFunctionCmd.fixupFunctionBody(currentProgram, function, monitor);
					registered++;
				}
				sitesDone++;
			}
			println("tables applied: " + sitesDone + "; entries typed: " + entries
				+ "; functions created at sites: " + madeFunction + "; failed entries: " + failed
				+ "; SWITCH-REGISTERED: " + registered);
			commit = true;
		}
		finally {
			currentProgram.endTransaction(tx, commit);
		}
	}

	private void parseArguments(String[] args) throws Exception {
		for (int i = 0; i < args.length; i++) {
			if ("--dry-run".equals(args[i])) {
				dryRun = true;
			}
			else if ("--tables".equals(args[i]) && i + 1 < args.length) {
				boolean header = true;
				for (String line : Files.readAllLines(Paths.get(args[++i]), StandardCharsets.UTF_8)) {
					if (header) {
						header = false;
						continue;
					}
					String[] p = line.split(",");
					if (p.length >= 4) {
						tables.add(new long[] { Long.parseLong(p[0].trim(), 16),
							Long.parseLong(p[1].trim(), 16), Long.parseLong(p[2].trim()),
							Long.parseLong(p[3].trim()) });
					}
				}
			}
		}
	}
}
