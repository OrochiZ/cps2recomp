/* ###
 * Manual switch registration, generation 2 (see SwitchOverrideByOffsetDataNew for the
 * original). Three ways to say where the table is, so nothing has to be pre-cleaned:
 *
 *   1. select the jump instruction + an ARRAY-typed table: the array's own length is
 *      the entry count, values are read from raw memory -- no cleanup, no per-entry select;
 *   2. select the jump instruction + defined single entries: the original behaviour;
 *   3. select the jump instruction + the table's first address (raw bytes) and type the
 *      entry count in the dialog that appears: raw memory is read, nothing needs defining.
 *
 * The three offset modes (relative to table start / relative to the jump / absolute) and
 * the registration mechanism (COMPUTED_JUMP refs + JumpTable override + body fixup) are
 * unchanged from the original script.
 */
//@category Repair

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

import ghidra.app.cmd.function.CreateFunctionCmd;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressIterator;
import ghidra.program.model.address.AddressSetView;
import ghidra.program.model.listing.Data;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.pcode.JumpTable;
import ghidra.program.model.symbol.RefType;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.SourceType;

public class SwitchOverrideByOffsetData2 extends GhidraScript {

	private static final String MODE_TABLE_RELATIVE = "Relative to Table Start (TableStart + Offset)";
	private static final String MODE_PC_RELATIVE = "Relative to Branch Instruction (JMP_Addr + Offset)";
	private static final String MODE_ABSOLUTE = "Absolute Address (Pointers / Absolute Values)";

	private Address branchind;

	@Override
	public void run() throws Exception {
		ArrayList<Address> destlist = new ArrayList<>();
		String mode = MODE_TABLE_RELATIVE;

		if (currentSelection != null && !currentSelection.isEmpty()) {
			List<String> choices = Arrays.asList(MODE_TABLE_RELATIVE, MODE_PC_RELATIVE,
				MODE_ABSOLUTE);
			mode = askChoice("Select Jump Target Calculation Mode",
				"How should the table values be interpreted?", choices, MODE_TABLE_RELATIVE);
			branchind = collect(currentSelection, destlist, mode);
		}
		else if (currentLocation != null) {
			branchind = collectPoint(destlist);
		}

		if (branchind == null) {
			println("Select the computed-jump instruction together with the table "
				+ "(array, defined entries, or just its first address), or put the cursor "
				+ "on the instruction with existing jump references.");
			return;
		}
		if (destlist.isEmpty()) {
			println("No destinations derived -- check the selection or the count you typed.");
			return;
		}
		Function function = getFunctionContaining(branchind);
		if (function == null) {
			println("Computed jump instruction must be in a Function body. (JMP 指令必须在函数里)");
			return;
		}

		Instruction instr = currentProgram.getListing().getInstructionAt(branchind);
		for (Reference ref : instr.getReferencesFrom()) {
			if (ref.getReferenceType() == RefType.COMPUTED_JUMP) {
				currentProgram.getReferenceManager().delete(ref);
			}
		}
		for (Address address : destlist) {
			instr.addOperandReference(0, address, RefType.COMPUTED_JUMP, SourceType.USER_DEFINED);
		}
		new JumpTable(branchind, destlist, true).writeOverride(function);
		CreateFunctionCmd.fixupFunctionBody(currentProgram, function, monitor);
		println("Registered switch at " + branchind + " with " + destlist.size() + " cases.");
	}

	/** Walks the selection: remembers the branch, then tries array -> defined entries -> raw. */
	private Address collect(AddressSetView select, ArrayList<Address> destlist, String mode)
			throws Exception {
		Listing listing = currentProgram.getListing();
		Address firstRaw = null;

		// pass 1: find the branch, an array, and the first defined/selected data address
		AddressIterator iter = select.getAddresses(true);
		while (iter.hasNext()) {
			Address addr = iter.next();
			Instruction inst = listing.getInstructionAt(addr);
			if (isComputedBranchInstruction(inst)) {
				branchind = addr;
				continue;
			}
			Data data = listing.getDefinedDataAt(addr);
			if (data != null && data.isArray()) {
				expandArray(data, destlist, mode);
				println("Array table at " + addr + ": " + data.getNumComponents() +
					" entries taken from the array itself.");
				return branchind;
			}
			if (firstRaw == null) {
				firstRaw = addr;
			}
		}

		// pass 2: original behaviour -- defined single entries of equal length
		Address firstdata = null;
		int firstlen = 0;
		iter = select.getAddresses(true);
		while (iter.hasNext()) {
			Address addr = iter.next();
			Instruction inst = listing.getInstructionAt(addr);
			if (inst != null && addr.equals(branchind)) {
				continue;
			}
			Data data = listing.getDefinedDataAt(addr);
			if (data == null) {
				continue;
			}
			int len = data.getLength();
			if (firstdata == null) {
				firstdata = addr;
				firstlen = len;
			}
			if (len == firstlen) {
				addDestination(addr, firstdata, len, mode, destlist);
			}
		}
		if (!destlist.isEmpty()) {
			return branchind;
		}

		// pass 3: raw bytes from the first selected address, count typed by the user
		if (firstRaw == null) {
			return branchind;
		}
		int count = askInt("Table entry count", "Entries in the table at " + firstRaw + "?");
		int size = askChoice("Entry size", "Element size?", Arrays.asList(2, 4), 2);
		for (int i = 0; i < count; i++) {
			addDestination(firstRaw.add((long) i * size), firstRaw, size, mode, destlist);
		}
		println("Raw table at " + firstRaw + ": " + count + " entries of " + size + " bytes "
			+ "(no data definitions needed).");
		return branchind;
	}

	private void expandArray(Data array, ArrayList<Address> destlist, String mode)
			throws Exception {
		Address base = array.getAddress();
		int len = array.getBaseDataType().getLength();  // element length
		if (len <= 0) {
			len = array.getLength() / Math.max(1, array.getNumComponents());
		}
		for (int i = 0; i < array.getNumComponents(); i++) {
			addDestination(base.add((long) i * len), base, len, mode, destlist);
		}
	}

	/** One entry: read len bytes at 'at' as a scalar and derive the destination. */
	private void addDestination(Address at, Address firstdata, int len, String mode,
			ArrayList<Address> destlist) throws Exception {
		long raw = (len == 4) ? (currentProgram.getMemory().getInt(at) & 0xffffffffL)
			: (currentProgram.getMemory().getShort(at) & 0xffffL);
		long offset = raw;
		if (len == 1) {
			offset = (byte) raw;
		}
		else if (len == 2) {
			offset = (short) raw;
		}
		else if (len == 4) {
			offset = (int) raw;
		}
		Address dest;
		if (mode.equals(MODE_ABSOLUTE)) {
			dest = firstdata.getNewAddress(raw);
		}
		else if (mode.equals(MODE_PC_RELATIVE) && branchind != null) {
			dest = branchind.add(offset);
		}
		else {
			dest = firstdata.add(offset);
		}
		if (dest != null) {
			destlist.add(dest);
		}
	}

	private Address collectPoint(ArrayList<Address> destlist) throws Exception {
		Address addr = currentLocation.getAddress();
		Instruction instr = currentProgram.getListing().getInstructionAt(addr);
		if (!isComputedBranchInstruction(instr)) {
			return null;
		}

		// the auto attempt: for a 'jmp/jsr (pc,dN.w)' the brief extension word carries the
		// table base; walk the raw entries and keep those landing on real instructions --
		// this measures the WHOLE table, where the existing references are only whatever
		// recordings or analyzers happened to put there (a subset that silently drops cases)
		int opcode = currentProgram.getMemory().getShort(addr) & 0xffff;
		if (opcode == 0x4EFB || opcode == 0x4EBB) {
			int brief = currentProgram.getMemory().getShort(addr.add(2)) & 0xffff;
			if ((brief & 0x0100) == 0) {
				int disp = brief & 0xff;
				if (disp >= 0x80) {
					disp -= 0x100;
				}
				Address base = addr.add(4 + disp);
				ArrayList<Address> walked = new ArrayList<>();
				Address a = base;
				while (currentProgram.getMemory().getBlock(a) != null) {
					int offset = currentProgram.getMemory().getShort(a) & 0xffff;
					if (offset >= 0x8000) {
						offset -= 0x10000;
					}
					Address target = base.add(offset);
					if (currentProgram.getListing().getInstructionAt(target) == null) {
						break;
					}
					walked.add(target);
					a = a.add(2);
				}
				int refCount = 0;
				for (Reference r : instr.getReferencesFrom()) {
					if (r.getReferenceType().isJump()) {
						refCount++;
					}
				}
				if (walked.size() >= 2 && askYesNo("Use the whole table?",
					"Walked " + walked.size() + " entries at " + base
						+ " (the existing references only hold " + refCount
						+ "). Register the full table?")) {
					destlist.addAll(walked);
					return addr;
				}
			}
		}

		// the old behaviour: whatever jump references already exist
		for (Reference reference : instr.getReferencesFrom()) {
			if (reference.getReferenceType().isJump()) {
				destlist.add(reference.getToAddress());
			}
		}
		return addr;
	}

	private boolean isComputedBranchInstruction(Instruction instr) {
		if (instr == null) {
			return false;
		}
		if (instr.getFlowType() == RefType.COMPUTED_JUMP
			|| instr.getFlowType() == RefType.COMPUTED_CALL) {
			return true;
		}
		return false;
	}
}
