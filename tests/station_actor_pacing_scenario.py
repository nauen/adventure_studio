"""One independent authored action on the existing Station evacuation panel."""

from adventure_studio.scumm_actor_cadence import ActorAnimationCadenceStep, ActorWalkPaceStep
from adventure_studio.scumm_project import AnimateActorStep, DelayStep, FaceActorStep, WalkActorStep, WaitActorStep

ACTOR = "SpeakerPilot"
IDENTITY = ("Airlock", "EvacuationPanel", "Pull")
START = 104
END = 216
Y = 132

STEPS = (
    ActorWalkPaceStep(ACTOR, 2, 2), ActorAnimationCadenceStep(ACTOR, 24),
    WalkActorStep(ACTOR, END, Y), WaitActorStep(ACTOR), DelayStep(1),
    ActorWalkPaceStep(ACTOR, 8, 2), WalkActorStep(ACTOR, START, Y), WaitActorStep(ACTOR), DelayStep(1),
    ActorWalkPaceStep(ACTOR, 2, 2), ActorAnimationCadenceStep(ACTOR, 4),
    WalkActorStep(ACTOR, END, Y), WaitActorStep(ACTOR), DelayStep(1),
    ActorWalkPaceStep(ACTOR, 8, 2), ActorAnimationCadenceStep(ACTOR, 2),
    WalkActorStep(ACTOR, START, Y), WaitActorStep(ACTOR),
    FaceActorStep(ACTOR, "E"), AnimateActorStep(ACTOR, "stand"),
)
