//@category Analysis
//@runtime Java
// A Ghidra port of cps2recomp's static discovery (tools/guess.py): what Ghidra's own
// analysis never does for hand-written-assembly ROMs, done generously and tagged.
//
//   --limit <hex>   end of the program ROM (default: end of the block containing 0)
//   --min-run <n>   pointer-table minimum entries (default 4, as guess.py)
//   --passes <n>    after() chaining rounds (default 10)
//   --dry-run       scan and report only
//
// Three phases, everything it creates carries a 'recguess' function tag:
//   seeds:  disassemble from the reset vector and the interrupt vectors (25..31) -- a ROM
//           with no defined entry point gets one for free;
//   tables: runs of >= min-run longwords whose every value lands on clean-decoding code --
//           the game's own handler tables; a function is created at each landing point;
//   after:  the byte after a routine's end is the next routine if it decodes cleanly
//           (ROM routines are packed back to back) -- chained until nothing new appears.
//
// The trial is commit-then-rollback: DisassembleCommand follows flow from one address,
// and if fewer than 3 instructions parse, everything it created is cleared again. Wrong
// guesses are therefore visible only as tagged functions, never as asserted truth; the
// companion ImportPcTrace recordings promote them (executed -> confirmed) later.

import java.util.ArrayList;
import java.util.List;

import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.address.AddressSetView;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;
import ghidra.program.model.listing.FunctionTagManager;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.mem.MemoryBlock;

public class RecGuesser extends GhidraScript {
	private long limit = -1;
	private int minRun = 4;
	private int passes = 10;
	private boolean dryRun;

	@Override
	public void run() throws Exception {
		parseArguments(getScriptArgs());
		if (limit < 0) {
			MemoryBlock block = currentProgram.getMemory().getBlock(toAddr(0L));
			if (block == null) {
				throw new IllegalArgumentException("no block at 0; pass --limit");
			}
			limit = block.getEnd().getOffset() + 1;
		}
		println("Program: " + currentProgram.getDomainFile().getPathname()
			+ "  limit " + Long.toHexString(limit) + (dryRun ? "  [dry run]" : ""));
		ensureTags();

		// phase 1: seeds -- the reset and interrupt vectors
		int seeds = 0;
		for (int v = 0; v < 256; v++) {
			Address vec = toAddr(4L * v);
			if (currentProgram.getMemory().getBlock(vec) == null) {
				break;
			}
			boolean interesting = v == 1 || (v >= 25 && v <= 31);  // reset + autovectors
			if (!interesting) {
				continue;
			}
			long target = currentProgram.getMemory().getInt(vec) & 0xffffffffL;
			if (target >= 2 && target < limit && (target & 1) == 0 && trial(toAddr(target))) {
				seeds++;
				if (!dryRun) {
					createTagged(toAddr(target), "recguess-seed");
				}
			}
		}
		println("seeds (reset + interrupts) alive: " + seeds);

		// phase 2: pointer-table harvest
		int tables = 0, targets = 0;
		for (long base = 0x400; base + 4 <= limit; base += 4) {
			MemoryBlock block = currentProgram.getMemory().getBlock(toAddr(base));
			if (block == null || !block.isInitialized()) {
				continue;
			}
			long run = 0, a = base;
			while (a + 4 <= limit) {
				long v = currentProgram.getMemory().getInt(toAddr(a)) & 0xffffffffL;
				if (v < 2 || v >= limit || (v & 1) != 0) {
					break;
				}
				run++;
				a += 4;
			}
			if (run < minRun) {
				continue;
			}
			// every entry must land on clean code (existing instruction or clean trial)
			List<Long> good = new ArrayList<>();
			for (long e = base; e < base + run * 4; e += 4) {
				long t = currentProgram.getMemory().getInt(toAddr(e)) & 0xffffffffL;
				Address ta = toAddr(t);
				if (currentProgram.getListing().getInstructionAt(ta) != null || trial(ta)) {
					good.add(t);
				}
				else {
					good = null;
					break;
				}
			}
			if (good == null || good.isEmpty()) {
				base = a;  // skip past the rejected run
				continue;
			}
			tables++;
			targets += good.size();
			if (!dryRun) {
				currentProgram.getBookmarkManager().setBookmark(toAddr(base), "ANALYSIS",
					"recguess-table", run + " entries");
				for (long t : good) {
					createTagged(toAddr(t), "recguess-table");
				}
			}
			base = a;
		}
		println("pointer tables found: " + tables + " (" + targets + " landing points)");

		// phase 3: after() -- routines are packed back to back
		int after = 0;
		for (int pass = 0; pass < passes; pass++) {
			int fresh = 0;
			FunctionIterator it = currentProgram.getFunctionManager().getFunctions(true);
			List<Address> candidates = new ArrayList<>();
			while (it.hasNext()) {
				Function f = it.next();
				Address end = f.getBody().getMaxAddress();
				Address next = end.add(1);
				if ((next.getOffset() & 1) != 0) {
					next = next.add(1);
				}
				if (next.getOffset() >= limit
					|| currentProgram.getListing().getInstructionAt(next) != null
					|| currentProgram.getListing().getInstructionContaining(next) != null
					|| currentProgram.getFunctionManager().getFunctionAt(next) != null) {
					continue;
				}
				candidates.add(next);
			}
			for (Address next : candidates) {
				if (trial(next)) {
					fresh++;
					if (!dryRun) {
						createTagged(next, "recguess-after");
					}
				}
			}
			after += fresh;
			if (fresh == 0) {
				break;
			}
		}
		println("after() routines chained: " + after);
		println("function count now: " + currentProgram.getFunctionManager().getFunctionCount());
	}

	/** Disassembles from 'start' (flow-following); if fewer than 3 instructions parse from
	 *  there, everything the trial created is rolled back and false is returned. In a dry
	 *  run nothing is committed, so only already-disassembled targets count. */
	private boolean trial(Address start) throws Exception {
		if (currentProgram.getListing().getInstructionAt(start) != null) {
			return true;
		}
		if (dryRun || currentProgram.getListing().getInstructionContaining(start) != null) {
			return false;
		}
		DisassembleCommand cmd = new DisassembleCommand(start, null, true);
		cmd.enableCodeAnalysis(false);
		cmd.applyTo(currentProgram, monitor);
		if (countFrom(start) >= 3) {
			return true;
		}
		AddressSetView made = cmd.getDisassembledAddressSet();
		if (made != null) {
			for (ghidra.program.model.address.AddressRange r : made) {
				currentProgram.getListing().clearCodeUnits(r.getMinAddress(),
					r.getMaxAddress().add(1), false);
			}
		}
		return false;
	}

	private int countFrom(Address start) throws Exception {
		Listing listing = currentProgram.getListing();
		int n = 0;
		Address a = start;
		InstructionIterator it = listing.getInstructions(start, true);
		while (it.hasNext() && n < 6) {
			Instruction insn = it.next();
			if (!insn.getAddress().equals(a)) {
				break;  // a hole: the decode stopped
			}
			n++;
			a = insn.getMaxAddress().add(1);
		}
		return n;
	}

	private void createTagged(Address entry, String tag) throws Exception {
		Function f = currentProgram.getFunctionManager().getFunctionAt(entry);
		if (f == null) {
			f = createFunction(entry, String.format("sub_%06x", entry.getOffset()));
		}
		if (f != null && !f.isDeleted()) {
			f.addTag(tag);
		}
	}

	private void ensureTags() {
		FunctionTagManager manager = currentProgram.getFunctionManager().getFunctionTagManager();
		String[][] tags = {
			{ "recguess-seed", "reset/interrupt vector target (cps2recomp port)" },
			{ "recguess-table", "landing point of a pointer-table run (cps2recomp port)" },
			{ "recguess-after", "routine packed after another routine's end (cps2recomp port)" } };
		for (String[] t : tags) {
			if (manager.getFunctionTag(t[0]) == null) {
				manager.createFunctionTag(t[0], t[1]);
			}
		}
	}

	private void parseArguments(String[] args) {
		for (int i = 0; i < args.length; i++) {
			if ("--dry-run".equals(args[i])) {
				dryRun = true;
			}
			else if ("--limit".equals(args[i]) && i + 1 < args.length) {
				limit = Long.parseLong(args[++i], 16);
			}
			else if ("--min-run".equals(args[i]) && i + 1 < args.length) {
				minRun = Integer.parseInt(args[++i]);
			}
			else if ("--passes".equals(args[i]) && i + 1 < args.length) {
				passes = Integer.parseInt(args[++i]);
			}
		}
	}
}
