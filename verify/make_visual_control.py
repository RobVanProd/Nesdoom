"""Same combat world with only flash and corpse drawing disabled."""
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text();before='lda viscount\n bne @endActors\n ldx corpseIndex';assert before in s;s=s.replace(before,'lda #1 ; comparison: do not draw corpse\n bne @endActors\n ldx corpseIndex',1)
before='actorFlags:\n lda hurtTimer';assert before in s;s=s.replace(before,'actorFlags:\n lda #0 ; comparison: ordinary actor palette',1)
before='ldx nearFirstMob\n lda hurtTimer';assert before in s;s=s.replace(before,'ldx nearFirstMob\n lda #0 ; comparison: ordinary narrow actor palette',1)
Path(sys.argv[2]).write_text(s)
