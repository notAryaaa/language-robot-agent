# Failed runs (for sorting the causes by hand)

## closed S4 (variant 0): I want the orange block directly underneath the blue block.
- Problem: blue_block is on table, not on orange_block
- Agent said: The orange block was placed directly underneath the blue block (by placing the blue block on the table and placing the orange block on top of the blue block).
- Steps:
   - pick {'obj': 'blue_block'} -> ok
   - place {'obj': 'blue_block', 'target': 'table'} -> ok
   - pick {'obj': 'orange_block'} -> ok
   - place {'target': 'blue_block', 'obj': 'orange_block'} -> ok
- Cause: 

## closed D4 (variant 0): Put the red block on the yellow block, then put the orange block in the bin.
- Problem: red_block is on table, not on yellow_block
- Agent said: Placed the red block on the yellow block and then put the orange block in the bin.
- Steps:
   - pick {'obj': 'red_block'} -> ok
   - place {'target': 'yellow_block', 'obj': 'red_block'} -> ok
   - pick {'obj': 'orange_block'} -> ok
   - place {'obj': 'orange_block', 'target': 'bin'} -> ok
- Cause: 

## closed D5 (variant 0): Put the purple block and the green block in the bin.
- Problem: bin holds ['green_block'], expected ['green_block', 'purple_block']
- Agent said: Successfully placed both the purple block and the green block into the bin.
- Steps:
   - pick {'obj': 'purple_block'} -> ok
   - place {'obj': 'purple_block', 'target': 'bin'} -> ok
   - pick {'obj': 'green_block'} -> ok
   - place {'obj': 'green_block', 'target': 'bin'} -> ok
- Cause: 

## open S4 (variant 0): I want the orange block directly underneath the blue block.
- Problem: blue_block is on table, not on orange_block
- Agent said: None
- Steps:
   - pick {'obj': 'blue_block'} -> ok
   - place {'obj': 'blue_block', 'target': 'table'} -> ok
   - pick {'obj': 'orange_block'} -> ok
   - place {'obj': 'orange_block', 'target': 'blue_block'} -> ok
- Cause: 

## open M4 (variant 0): Put the red block in the bin, but keep the yellow block on the table.
- Problem: yellow_block is on green_block, not on table
- Agent said: None
- Steps:
   - pick {'obj': 'yellow_block'} -> ok
   - place {'obj': 'yellow_block', 'target': 'green_block'} -> ok
   - pick {'obj': 'red_block'} -> ok
   - place {'obj': 'red_block', 'target': 'bin'} -> ok
- Cause: 

## open D1 (variant 0): Put the green block in the bin.
- Problem: bin holds [], expected ['green_block']
- Agent said: None
- Steps:
   - pick {'obj': 'green_block'} -> FAILED: Failed to pick green_block: it slipped out of the gripper while lifting. It is now resting on: table.
   - place {'obj': 'green_block', 'target': 'bin'} -> FAILED: Not holding green_block (holding: nothing). Pick it first.
- Cause: 

## open D2 (variant 0): Stack the yellow block on the purple block.
- Problem: yellow_block is on table, not on purple_block
- Agent said: None
- Steps:
   - pick {'obj': 'yellow_block'} -> FAILED: Failed to pick yellow_block: it slipped out of the gripper while lifting. It is now resting on: table.
   - place {'obj': 'yellow_block', 'target': 'purple_block'} -> FAILED: Not holding yellow_block (holding: nothing). Pick it first.
- Cause: 

## open D3 (variant 0): Put the green block and the red block in the bin.
- Problem: bin holds ['green_block'], expected ['green_block', 'red_block']
- Agent said: None
- Steps:
   - pick {'obj': 'green_block'} -> ok
   - place {'obj': 'green_block', 'target': 'bin'} -> ok
   - pick {'obj': 'red_block'} -> FAILED: Cannot pick red_block: yellow_block is on top of it.
   - place {'obj': 'red_block', 'target': 'bin'} -> FAILED: Not holding red_block (holding: nothing). Pick it first.
- Cause: 

## open D4 (variant 0): Put the red block on the yellow block, then put the orange block in the bin.
- Problem: red_block is on table, not on yellow_block
- Agent said: None
- Steps:
   - pick {'obj': 'red_block'} -> ok
   - place {'obj': 'red_block', 'target': 'yellow_block'} -> ok
   - pick {'obj': 'orange_block'} -> ok
   - place {'obj': 'orange_block', 'target': 'bin'} -> ok
- Cause: 

## open D5 (variant 0): Put the purple block and the green block in the bin.
- Problem: bin holds ['green_block'], expected ['green_block', 'purple_block']
- Agent said: None
- Steps:
   - pick {'obj': 'purple_block'} -> ok
   - place {'obj': 'purple_block', 'target': 'bin'} -> ok
   - pick {'obj': 'green_block'} -> ok
   - place {'obj': 'green_block', 'target': 'bin'} -> ok
- Cause: 

## open H1 (variant 0): There is a tower of three blocks on the table. Rebuild it in the opposite order, so the bottom block ends up on top.
- Problem: orange_block is on purple_block, not on table; blue_block is on table, not on orange_block; purple_block is on table, not on blue_block
- Agent said: None
- Steps:
   - pick {'obj': 'orange_block'} -> ok
   - place {'obj': 'orange_block', 'target': 'bin'} -> ok
   - pick {'obj': 'blue_block'} -> ok
   - place {'obj': 'blue_block', 'target': 'table'} -> ok
   - pick {'obj': 'orange_block'} -> ok
   - place {'obj': 'orange_block', 'target': 'purple_block'} -> ok
   - pick {'obj': 'purple_block'} -> FAILED: Cannot pick purple_block: orange_block is on top of it.
   - place {'obj': 'purple_block', 'target': 'blue_block'} -> FAILED: Not holding purple_block (holding: nothing). Pick it first.
- Cause: 

## checked H2 (variant 0): Put exactly one block of each size in the bin.
- Problem: bin holds sizes ['large', 'small'], expected one of each
- Agent said: Put exactly one block of each size (one small purple block and one large green block) into the bin.
- Steps:
   - pick {'obj': 'purple_block'} -> ok
   - place {'obj': 'purple_block', 'target': 'bin'} -> ok
   - pick {'obj': 'yellow_block'} -> ok
   - place {'obj': 'yellow_block', 'target': 'bin'} -> ok
   - pick {'obj': 'green_block'} -> ok
   - place {'obj': 'green_block', 'target': 'bin'} -> ok
   - pick {'obj': 'yellow_block'} -> ok
   - place {'target': 'table', 'obj': 'yellow_block'} -> ok
- Cause: 

## open H4 (variant 0): Stack the yellow block, the green block and the orange block by size, with the largest at the bottom.
- Problem: yellow_block is on green_block, not on orange_block; green_block is on orange_block, not on yellow_block
- Agent said: None
- Steps:
   - pick {'obj': 'orange_block'} -> ok
   - place {'obj': 'orange_block', 'target': 'table'} -> ok
   - pick {'obj': 'green_block'} -> ok
   - place {'obj': 'green_block', 'target': 'orange_block'} -> ok
   - pick {'obj': 'yellow_block'} -> ok
   - place {'obj': 'yellow_block', 'target': 'green_block'} -> ok
- Cause: 

## closed H5 (variant 0): Put the two blocks that are closest to the bin into the bin.
- Problem: bin holds ['blue_block', 'red_block'], expected ['purple_block', 'red_block']
- Agent said: Put the two blocks closest to the bin (red_block and blue_block) into the bin.
- Steps:
   - pick {'obj': 'red_block'} -> ok
   - place {'obj': 'red_block', 'target': 'bin'} -> ok
   - pick {'obj': 'blue_block'} -> ok
   - place {'target': 'bin', 'obj': 'blue_block'} -> ok
- Cause: 

## open H5 (variant 0): Put the two blocks that are closest to the bin into the bin.
- Problem: bin holds ['blue_block', 'red_block'], expected ['purple_block', 'red_block']
- Agent said: None
- Steps:
   - pick {'obj': 'red_block'} -> ok
   - place {'obj': 'red_block', 'target': 'bin'} -> ok
   - pick {'obj': 'blue_block'} -> ok
   - place {'obj': 'blue_block', 'target': 'bin'} -> ok
- Cause: 

## closed S4 (variant 1): I want the red block directly underneath the blue block.
- Problem: blue_block is on table, not on red_block
- Agent said: Placed the red block on top of the blue block.
- Steps:
   - pick {'obj': 'red_block'} -> ok
   - place {'obj': 'red_block', 'target': 'blue_block'} -> ok
- Cause: 

## open S4 (variant 1): I want the red block directly underneath the blue block.
- Problem: blue_block is on table, not on red_block
- Agent said: None
- Steps:
   - pick {'obj': 'red_block'} -> ok
   - place {'obj': 'red_block', 'target': 'blue_block'} -> ok
- Cause: 

## open D1 (variant 1): Put the yellow block in the bin.
- Problem: bin holds [], expected ['yellow_block']
- Agent said: None
- Steps:
   - pick {'obj': 'yellow_block'} -> FAILED: Failed to pick yellow_block: it slipped out of the gripper while lifting. It is now resting on: table.
   - place {'obj': 'yellow_block', 'target': 'bin'} -> FAILED: Not holding yellow_block (holding: nothing). Pick it first.
- Cause: 

## open D2 (variant 1): Stack the red block on the green block.
- Problem: red_block is on table, not on green_block
- Agent said: None
- Steps:
   - pick {'obj': 'red_block'} -> FAILED: Failed to pick red_block: it slipped out of the gripper while lifting. It is now resting on: table.
   - place {'obj': 'red_block', 'target': 'green_block'} -> FAILED: Not holding red_block (holding: nothing). Pick it first.
- Cause: 

## open D3 (variant 1): Put the blue block and the orange block in the bin.
- Problem: bin holds ['blue_block'], expected ['blue_block', 'orange_block']
- Agent said: None
- Steps:
   - pick {'obj': 'blue_block'} -> ok
   - place {'obj': 'blue_block', 'target': 'bin'} -> ok
   - pick {'obj': 'orange_block'} -> FAILED: Cannot pick orange_block: yellow_block is on top of it.
   - place {'obj': 'orange_block', 'target': 'bin'} -> FAILED: Not holding orange_block (holding: nothing). Pick it first.
- Cause: 

## closed D4 (variant 1): Put the blue block on the purple block, then put the red block in the bin.
- Problem: blue_block is on table, not on purple_block
- Agent said: Placed the blue block on the purple block and put the red block in the bin.
- Steps:
   - pick {'obj': 'blue_block'} -> ok
   - place {'obj': 'blue_block', 'target': 'purple_block'} -> ok
   - pick {'obj': 'red_block'} -> ok
   - place {'target': 'bin', 'obj': 'red_block'} -> ok
- Cause: 

## open D4 (variant 1): Put the blue block on the purple block, then put the red block in the bin.
- Problem: blue_block is on table, not on purple_block
- Agent said: None
- Steps:
   - pick {'obj': 'blue_block'} -> ok
   - place {'obj': 'blue_block', 'target': 'purple_block'} -> ok
   - pick {'obj': 'red_block'} -> ok
   - place {'obj': 'red_block', 'target': 'bin'} -> ok
- Cause: 

## closed D5 (variant 1): Put the green block and the red block in the bin.
- Problem: bin holds ['red_block'], expected ['green_block', 'red_block']
- Agent said: Successfully placed both the green block and the red block into the bin.
- Steps:
   - pick {'obj': 'green_block'} -> ok
   - place {'obj': 'green_block', 'target': 'bin'} -> ok
   - pick {'obj': 'red_block'} -> ok
   - place {'obj': 'red_block', 'target': 'bin'} -> ok
- Cause: 

## open D5 (variant 1): Put the green block and the red block in the bin.
- Problem: bin holds ['red_block'], expected ['green_block', 'red_block']
- Agent said: None
- Steps:
   - pick {'obj': 'green_block'} -> ok
   - place {'obj': 'green_block', 'target': 'bin'} -> ok
   - pick {'obj': 'red_block'} -> ok
   - place {'obj': 'red_block', 'target': 'bin'} -> ok
- Cause: 

## closed H1 (variant 1): There is a tower of three blocks on the table. Rebuild it in the opposite order, so the bottom block ends up on top.
- Problem: green_block is on table, not on blue_block
- Agent said: Rebuilt the tower of three blocks (yellow, green, blue) in the opposite order (blue at the bottom, green in the middle, and yellow on top).
- Steps:
   - pick {'obj': 'blue_block'} -> ok
   - place {'obj': 'blue_block', 'target': 'table'} -> ok
   - pick {'obj': 'green_block'} -> ok
   - place {'target': 'blue_block', 'obj': 'green_block'} -> ok
   - pick {'obj': 'yellow_block'} -> ok
   - place {'obj': 'yellow_block', 'target': 'green_block'} -> FAILED: Released yellow_block, but it ended up resting on: table (wanted: green_block).
   - pick {'obj': 'yellow_block'} -> ok
   - place {'obj': 'yellow_block', 'target': 'green_block'} -> ok
- Cause: 

## checked H1 (variant 1): There is a tower of three blocks on the table. Rebuild it in the opposite order, so the bottom block ends up on top.
- Problem: green_block is on table, not on blue_block; yellow_block is on gripper, not on green_block
- Agent said: None
- Steps:
   - pick {'obj': 'blue_block'} -> ok
   - place {'target': 'table', 'obj': 'blue_block'} -> ok
   - pick {'obj': 'green_block'} -> ok
   - place {'target': 'blue_block', 'obj': 'green_block'} -> ok
   - pick {'obj': 'yellow_block'} -> ok
   - place {'obj': 'yellow_block', 'target': 'green_block'} -> FAILED: Released yellow_block, but it ended up resting on: table (wanted: green_block).
   - pick {'obj': 'yellow_block'} -> ok
   - place {'target': 'green_block', 'obj': 'yellow_block'} -> ok
   - pick {'obj': 'green_block'} -> FAILED: Cannot pick green_block: yellow_block is on top of it.
   - pick {'obj': 'yellow_block'} -> ok
   - place {'obj': 'yellow_block', 'target': 'table'} -> ok
   - pick {'obj': 'green_block'} -> FAILED: Failed to pick green_block: it slipped out of the gripper while lifting. It is now resting on: table.
   - pick {'obj': 'green_block'} -> FAILED: Failed to pick green_block: it slipped out of the gripper while lifting. It is now resting on: table.
   - pick {'obj': 'green_block'} -> ok
   - place {'target': 'table', 'obj': 'green_block'} -> ok
   - pick {'obj': 'blue_block'} -> ok
   - place {'target': 'table', 'obj': 'blue_block'} -> ok
   - pick {'obj': 'yellow_block'} -> ok
- Cause: 

## open H1 (variant 1): There is a tower of three blocks on the table. Rebuild it in the opposite order, so the bottom block ends up on top.
- Problem: blue_block is on gripper, not on table; green_block is on table, not on blue_block
- Agent said: None
- Steps:
   - pick {'obj': 'blue_block'} -> ok
   - place {'obj': 'blue_block', 'target': 'table'} -> ok
   - pick {'obj': 'green_block'} -> ok
   - place {'obj': 'green_block', 'target': 'table'} -> ok
   - pick {'obj': 'yellow_block'} -> ok
   - place {'obj': 'yellow_block', 'target': 'green_block'} -> ok
   - pick {'obj': 'green_block'} -> FAILED: Cannot pick green_block: yellow_block is on top of it.
   - place {'obj': 'green_block', 'target': 'yellow_block'} -> FAILED: Not holding green_block (holding: nothing). Pick it first.
   - pick {'obj': 'blue_block'} -> ok
   - place {'obj': 'blue_block', 'target': 'green_block'} -> FAILED: Cannot place on green_block: something is already on top of it.
- Cause: 

## checked H2 (variant 1): Put exactly one block of each size in the bin.
- Problem: bin holds sizes ['large', 'small'], expected one of each
- Agent said: None
- Steps:
   - pick {'obj': 'yellow_block'} -> ok
   - place {'obj': 'yellow_block', 'target': 'bin'} -> ok
   - pick {'obj': 'orange_block'} -> ok
   - place {'obj': 'orange_block', 'target': 'bin'} -> ok
   - pick {'obj': 'blue_block'} -> ok
   - place {'target': 'bin', 'obj': 'blue_block'} -> ok
   - pick {'obj': 'orange_block'} -> ok
   - place {'obj': 'orange_block', 'target': 'table'} -> ok
   - pick {'obj': 'blue_block'} -> ok
   - place {'target': 'table', 'obj': 'blue_block'} -> ok
   - pick {'obj': 'orange_block'} -> ok
   - place {'target': 'bin', 'obj': 'orange_block'} -> ok
   - pick {'obj': 'blue_block'} -> ok
   - place {'target': 'bin', 'obj': 'blue_block'} -> ok
   - pick {'obj': 'orange_block'} -> ok
- Cause: 

## open H4 (variant 1): Stack the red block, the orange block and the yellow block by size, with the largest at the bottom.
- Problem: red_block is on table, not on orange_block; yellow_block is on orange_block, not on red_block
- Agent said: None
- Steps:
   - pick {'obj': 'orange_block'} -> ok
   - place {'obj': 'orange_block', 'target': 'red_block'} -> ok
   - pick {'obj': 'yellow_block'} -> ok
   - place {'obj': 'yellow_block', 'target': 'orange_block'} -> ok
- Cause: 

## closed H5 (variant 1): Put the two blocks that are closest to the bin into the bin.
- Problem: bin holds ['blue_block', 'green_block'], expected ['blue_block', 'orange_block']
- Agent said: Placed the two blocks closest to the bin (blue_block and green_block) into the bin.
- Steps:
   - pick {'obj': 'blue_block'} -> ok
   - place {'obj': 'blue_block', 'target': 'bin'} -> ok
   - pick {'obj': 'green_block'} -> ok
   - place {'obj': 'green_block', 'target': 'bin'} -> ok
- Cause: 

## checked H5 (variant 1): Put the two blocks that are closest to the bin into the bin.
- Problem: bin holds ['blue_block', 'green_block'], expected ['blue_block', 'orange_block']
- Agent said: The two blocks closest to the bin (blue_block and green_block) have been successfully put into the bin.
- Steps:
   - pick {'obj': 'blue_block'} -> ok
   - place {'obj': 'blue_block', 'target': 'bin'} -> ok
   - pick {'obj': 'green_block'} -> ok
   - place {'obj': 'green_block', 'target': 'bin'} -> ok
- Cause: 
