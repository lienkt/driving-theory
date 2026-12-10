Task 1: Dowload sign images
task: find all pictures in this website base on this condition:
link: https://www.trafficrules.be/en/regelgeving/2024005817~0mocswfbry#mxuac0xwkj

task:

1. read html structure
2. find all row of tables that include image and the source of that image include: "/media/image/orig/".
for example: <img src="/media/image/orig/c30672a5ef3a9e4e496ea0f6975b36b67d8cb821.png" alt="D14.png" width="120" height="120">
Then you can find the link of the source like this: Current source https://www.trafficrules.be/media/image/orig/c30672a5ef3a9e4e496ea0f6975b36b67d8cb821.png
And download the image with the name is the first column of the same row include that image.
For example: <tr style="height: 28px;">
<td style="height: 28px; width: 6.96851%;">D14</td>
<td class="text-center" style="height: 28px; width: 15.6946%;"><img src="/media/image/orig/c30672a5ef3a9e4e496ea0f6975b36b67d8cb821.png" alt="D14.png" width="120" height="120"></td>
</tr>
So the name of the image will be D14.png and it is store in sign_images folder
3. create signs.json file by list all images in sign_images folder and group it by the group name like A, B,...

Task 2: review signs and re draw sign images

1. Base on match_name_sign.json. the images from sources/sign_images are standard so create images in content/signs/code-2024 in svg. Follow the rule in :
   rule: # Build a High-Quality PNG to SVG Vectorization Pipeline
2. during the time you work on this task let update which images have created; cannot find sources to create;... and group it in matching_and_correct_result.json file

rule: # Build a High-Quality PNG to SVG Vectorization Pipeline

I want to convert PNG icons into clean, high-quality SVG files.

**Important: Do NOT redraw the icons using AI or manually approximate their shapes with basic SVG paths.** The current AI-generated redraws look inaccurate and have poor geometry.

Instead, build a proper image vectorization pipeline.

### Requirements

1. Inspect the input PNG:
   - Detect whether it is monochrome or multi-color.
   - Detect transparent or solid backgrounds.
   - Identify image dimensions and quality.

2. Preprocess the image:
   - Remove unwanted background when appropriate.
   - Improve contrast.
   - Remove noise and isolated pixels.
   - Preserve the original proportions and silhouette.

3. Vectorize:
   - Use Potrace for monochrome icons.
   - Use VTracer for multi-color icons.
   - Generate real SVG paths, not embedded PNG images.

4. Optimize SVG:
   - Remove unnecessary nodes.
   - Simplify paths without changing the original silhouette significantly.
   - Preserve smooth curves, sharp corners and symmetry.
   - Preserve original colors.
   - Use a consistent viewBox.
   - Remove unnecessary metadata and invisible objects.

5. Quality validation:
   - Render the generated SVG back to PNG.
   - Compare it visually with the source PNG.
   - Check proportions, contours, symmetry and small details.
   - Detect whether the SVG still contains an embedded raster image.

6. Output:
   - Save the final SVG.
   - Save a preview PNG.
   - Generate a side-by-side comparison of the original and converted image.

### Important constraints

- Accuracy is more important than artistic interpretation.
- Do not invent, modify or add visual details.
- Do not distort the original geometry.
- Keep the SVG clean, lightweight and editable.
- Use open-source tools with compatible licenses.
- Make the pipeline reusable for batch conversion.

First inspect the project structure and recommend the best implementation. Then implement the pipeline and test it using sample icons.
