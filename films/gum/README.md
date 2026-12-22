# What happens when you swallow chewing gum?

This local Blender 5.0.1 project uses one character asset, 14 camera beats and a supplied English voice-over. No network call is needed with the existing CPU environment and cached English recognition model. The release includes the finished audio mix and the transcript. The original MP3 and character reference images are excluded. To rerun the narration analysis you need the original recording. The finished film and packed Blender edit play without it.

## Reuse

Open Character.blend and append its Portrait collection in a new Blender project. The body skeleton is **Alex | Body**. The mesh **Alex | Dermis** includes facial shape keys, an armature modifier and subdivision. The lower teeth, eye pivots, brows and gum are separate objects. Clear animation on a duplicate for a new performance. Frames 1–148 cover the opening performance and 563–720 cover the closing performance. The intervening frames are for the cutaways in the movie project. Walk.blend is a separate 48-frame movement test. It is not a segment of the film.

In Studio.blend use **01 | Animation** for the character and organs and **02 | Sound and text** for the packed soundtrack, scene strip and editable captions. The full MP4 uses the Mesa software shader in photo.py. Blender's native materials, environment and text strips give a different preview. The final grade, timed titles and word highlights are applied in finish.py. The voice is the narration over the action. The actor chews and reacts, with no on-camera dialogue.

## Reference review

I compared the proof frames visually with the supplied expression sheet and the portrait of the character holding gum. The reference images were visible inline. There was no multiview scan or source mesh. The model uses the same design cues throughout the film, including a dark side part, curved forelock, gray-streaked brows, warm complexion, brown irises, lavender shirt and cyan background.

The first proof exposed visible teeth through closed lips, eyelid intersections and a jagged collar. The revised rig resets the neutral shape keys, closes the lips, retracts the eyes slightly through blinks, adds cheek and jaw deformation, and reshapes the collar. The final proof also checks the grip, downward glance, smile and digestive sections. Compare Proof.jpg with Review.jpg. The hair is more sculpted than the reference and the exact face, profile, back of the head and lower-body proportions are estimates. This is a visual approximation. No numerical identity score was calculated.

## Biology and timing

The film illustrates an ordinary isolated piece. Nondigestible gum base generally moves through the intestines and exits with stool. Seven years is a myth. Transit time varies. Large amounts, especially with constipation, can rarely cause an obstruction. The spoken wording about stomach acid is simplified. Soluble components can dissolve in saliva before swallowing, and stomach acid alone does not explain all digestion. The on-screen clarification preserves the recorded wording.

The cutaway follows the esophagus, stomach, duodenum, selected small-bowel loops, colon and rectum. A separate enlarged longitudinal view shows a travelling muscular constriction behind the bolus. The teaching model compresses the path, wall layers and time. The gum is enlarged for visibility. Color particles illustrate dissolution, with no chemical or fluid simulation. This is not a clinical anatomy model.

Further reading includes [Mayo Clinic on swallowed gum](https://www.mayoclinic.org/digestive-system/expert-answers/faq-20058446) and [NIDDK on digestion](https://www.niddk.nih.gov/health-information/digestive-diseases/digestive-system-how-it-works). These links are for further reading and were not used to retrieve live medical advice.

## Files and recovery

* Script.txt is the transcript read from the upload. Words.json contains estimated starts. Two recognized homophones were corrected in the text. Conform.json records the four quiet intervals removed from the 30.589 s recording. No word was cut and playback speed was unchanged.
* The proof renders came before the full preview. The first preview was checked before the final portrait changes. The small mobile copy is encoded directly from the finished master. Verification.json reports local process times for the recorded passes, excluding manual inspection and development.
* The scripts in studio4 are for this recording. For a different script adapt plan.py, the performance cues and the camera times. Reuse the character directly in Blender without the original recording.

Use the existing studio2 dependencies from the repository root. Keep the original MP3 local. The included source bundle needs the same Blender Python environment with bpy and ModernGL. In the original workspace run the following to make a fresh production. The intermediate file named Gravity.blend is a shared internal filename in the new output folder. It never points to the earlier gravity release.

```sh
. /workspace/.film-bin/activate
bpy_python=/workspace/.film5/bin/python
out=build/new-gum
python studio4/plan.py build/gum/input.mp3 "$out"
"$bpy_python" studio4/render.py "$out" 360 proof
"$bpy_python" studio4/render.py "$out" 360 preview
python studio4/finish.py "$out" 360
"$bpy_python" studio4/render.py "$out" 720 master
python studio4/finish.py "$out" 720
"$bpy_python" studio2/package.py "$out" 720
"$bpy_python" studio4/performance.py "$out"
"$bpy_python" studio4/check.py "$out"
python studio4/verify.py "$out" build/gum/input.mp3
```

For recovery, keep the numbered JPEG folders, intermediate Blender scene, audio, plan and logs. Rerun the interrupted render command. It skips readable frames with correct dimensions. Then repeat the finishing and verification steps. Use a fresh folder when changing a scene or renderer. Verify a downloaded copy with `sha256sum -c SHA256SUMS`.

## Credits

The human topology, male shape, weights, joint definitions and facial expression deltas use CC0 assets from [MakeHuman Community MPFB2](https://github.com/makehumancommunity/mpfb2/tree/30c159e4632ce72a6c0c6ec9650987cf432608cc/src/mpfb/data). See studio2/assets/LICENSE.ASSETS.md. The expressions are from targets/expression/units/caucasian in that version. Groom, fitted clothes, motion, anatomy and effects are made for this production. The user supplied the visual design and MP3. Their rights and reuse conditions remain separate from the repository code license. No voice cloning or new speech synthesis was used. See studio2/ASSETS.md for recognition and font credits.
