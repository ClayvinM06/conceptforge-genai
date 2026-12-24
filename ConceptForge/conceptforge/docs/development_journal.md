# ConceptForge — Development Notes

This is a private evidence log used to **write** the three 300–400-word VLE reflective diary entries. Do not fabricate observations: fill it in after real work.

## Week 1 — 2–8 November 2026

**Conceptual understanding:**

During the first week, I focused on defining the objectives and general architecture of ConceptForge, an educational platform designed to generate personalised learning material using Generative AI tools.

The project will utilise a Transformer-based Large Language Model (LLM) to generate explanations, worked examples, and assessment questions. A key consideration was understanding the distinction between generating educational content and ensuring factual accuracy. Although LLMs can produce coherent explanations, their outputs may not necessarily be correct, notably when handling mathematical concepts.

I devided that ConceptForge should combine generative capabilities with deterministic Python-based validation and assessment mechanisms.

**Practical engagement:**

I setup the initial development environment using Python, GitHub and Streamlit.

I launched a working Streamlit prototype containing topic selection, difficulty settings, learning objectives and separate interface sections for learning, assessment and development milestones.

Three initial learning topics were selected: Q-learning, backpropagation, and Transformer self-attention. These subjects provide opportunities to investigate conceptual explanations and mathematical reasoning. 

I also initialised a GitHub repository and successfully uploaded the initial project structure to GitHub, establishing version control for subsequent development. 

**Methodological Learning and Challenges:**

One technical challenge I encountered involved configuring Git on Windows. Initially, the PowerShell couldn't recognise the **git** command, preventing repository initialisation. After resolving the Git configuration issue, I successfully created and pushed the initial commit. 

This challenge reinforced the importance of establising a reliable development environment before implementing more functionality. 

Another important design decision was to separate the user interface, content generation, validation and adaptive learning components. This modular approach should simplify debugging and allow individual components to be tested independently. 

**Ethical / societal considerations:**

A significant concern identified during planning was the possibility of AI-generated educational misinformation. Incorrect explanations or mathematical solutions could impose a negative effect on the learner's understanding. 

To address this, I intend to introduce a structured output validation, independent mathematical verification where feasible, and systematic evaluation of generated content. 

The project will also consider responsible AI use, particularly the importance of maintaining human oversight rather than treating generated educational material as automatically trustworthy. 

**Evidence:**
- Commit ID:
- Screenshot or file:
- Date:

**Reflection and next steps:**

This week highlighted that developing a reliable educational AI application requires more than integrating a generative model. Careful system design, validation and critical evaluation are equally important. 

The next stage in development will involve integrating the Gemini API and generating the first educational lesson, allowing me to begin evaluating the model's actual capabilities and limitations. 

## Week 2 — 9–15 November 2026

**Conceptual understanding:**

During the second week of development, I focused on integrating an LLM into my project to enable the generation of personalised educational content. This provided an opportunity to explore how transformer-based generative models can produce structured explanations based on specific instructions and learning objectives.

An important concept I explored was prompt engineering. I recognised that providing explicit instructions regarding content structure, difficulty level, and learning obectives allows greater control over the generated material. However, I also learned that producing well-structured content doesn't necessarily guarantee factual accuracy.

**Practical engagement:**

I successfully integrated Google Gemini's API into the existing Python and Streamlit architecture, enabling ConceptForge to generate educational lessons dynamically.

I implemented a lesson-generation component that constructs prompt according to the selected topic and difficulty level. The generated responses follow a predefined markdown structure containing learning objectives, explanations, worked examples, key takeaways and self assessment questions. 

I also implemented functionality to save the generated lessons as JSON files, including the original prompt, model information, generation settings, output and timestamp. This will support reproducibiltiy and future experimentation.

The first successful generation involved a beginner-level Q-learning lesson. I also tested the generation functionality across the other learning configurations and topics. 

**Methodological Learning and Challenges:**

An important challenge involved evaluating whether the generated educational content was technically accurate. 

During the evaluation of the Q-learning lesson, the model successfully demonstrated the update equation and produces a mathematically correct result of 56.5. However, I identified several conceptual imprecisions. These included an inconsistent definition of the learning rate's valid range, an oversimplified interpretation of the Q-function, and a description of estimated future Q-values as thoguh they represented guaranteed optimal outcomes.

Although these issues did not affect the mathematical calculation, they highlighted an important limitation of Generative AI in educational applications. A response can be mathematically correct and well structured while still containing potentially misleading conceptual explanations.

Consequently, I recognised the importance of improving prompt specificity and introducing systematic content validation. These observations will guide the development of more structured generation and evaluation mechanisms in the subsequent weeks. 

**Ethical / societal considerations:**

A significant concern identified during experimentation was the reliability of AI-generated educational material. Students may interpret confidently presented explanations as factual, potentially reinforcing misunderstandings.

This reinforced the importance of incorporating independent validation and maintaining human oversight throughout the content-generation process.

I also recognized the need to document prompts, generation settings and subsequent modifications to ensure transparency regarding the role of Generative AI.

**Reflection and next steps:**

This week's progress demonstrated the practical capabilities of LLMs in educational content production while highlighting their limitations.

The next development stage will focus on implementing structured JSON generation using Pydantic schemas, improving output consistency and introducing validation mechanisms.

These improvements should provide a more reliable foundation for the future quiz-generation and adaptive learning components.

## Week 3 — 16–22 November 2026

**Conceptual understanding:**

During the third week of development, I focused on improving the structure, consistency and reliability of AI-generated educational content. Following the initial Gemini integration, I recognized that generating lessons in Markdown provided limited control over individual content components.

I explored structured output generation using JSON and Pydantic schemas. This approach allows specific requirements to be imposed on generated lessons, including predefined fields for explanations, mathematical symbols, worked examples and assessment questions.

An important distinction I learned was that structural validation does not guarantee factual accuracy. Although a generated response may satisfy all predefined schema requirements, its explanations and calculations may still contain inaccuracies.

**Practical engagement:**

I extended ConceptForge by implementing structured JSON generation using the Gemini API. I introduced Pydantic models to define the expected lesson format and developed validation mechanisms to check required fields, difficulty levels and content completeness.

The Streamlit interface was updated to support both the original Week 2 Markdown generation method and the new structured approach, allowing comparisons between them.

I successfully generated a structured beginner-level Q-learning lesson containing learning objectives, key concepts, mathematical definitions, a worked example and self-assessment questions.

The generated worked example produced an updated Q-value of 16.0, which I independently verified as mathematically correct.

I also implemented and executed six automated unit tests, all of which passed successfully.

**Methodological Learning and Challenges:**

One significant challenge occurred when Gemini returned the difficulty value "Beginner undergraduate" instead of the expected "Beginner". Although semantically appropriate, this caused the strict validation system to reject the response.

To resolve this, I refined the generation instructions and introduced difficulty normalization while preserving validation against genuinely incorrect difficulty levels.

This demonstrated the importance of balancing strict programmatic constraints with the variability of generative model outputs.

Comparing the Week 2 and Week 3 lessons also revealed improvements in content organization and some conceptual explanations. However, certain imprecisions remained, particularly regarding the Q-function and discount factor.

**Ethical / societal considerations:**

This week's experiments highlighted the risks associated with relying exclusively on automated validation for AI-generated educational material.

Even when a response passes structural checks and produces correct numerical results, conceptual inaccuracies may still mislead learners.

Consequently, I recognized the need for independent factual verification and human oversight, particularly when generating educational explanations involving mathematical or technical concepts.

**Reflection and next steps:**

Week 3 strengthened my understanding of structured generation, schema validation and the distinction between syntactic correctness and educational reliability.

The next stage will focus on refining educational content, introducing mathematical verification mechanisms and preparing the system for automatic quiz generation.

These improvements will support ConceptForge's longer-term objective of producing accurate, personalized and adaptive educational resources.

## Future entry milestones
- Entry 1 — by approximately 22 Nov: theory and initial text-generation experiments.
- Entry 2 — by approximately 6 Dec: prompting, structured output and quizzes.
- Entry 3 — by approximately 20 Dec: adaptation, validation and ethics.

The above are planning targets, not official VLE dates.

## Week 4 — Diagnosing misconceptions and adapting Q-learning practice

**Dates** 22–23 December 2026  
**Project** ConceptForge  
**Implementation commit** `ae840fe` on `main`

### 1. Conceptual Understanding

When I returned to the project, I wanted to see how much I could reasonably infer from a student's written answer. I used a Q-learning exercise where 22 is the correct temporal difference (TD) target, but the value stored in the Q-table should be 16. The same number could appear in a correct solution, an unfinished calculation or a misconception. I used these differences to test when the system should offer a correction and when it should ask for more information.

### 2. Practical Engagement

I integrated a Q-learning assessment into the Streamlit application. It contains two questions for each of five concepts. Gemini assesses written reasoning against a reference solution and a marking guide. When it flags a possible misconception, it must quote supporting evidence from the answer. Python checks the quotation and verifies numerical results for the two TD update questions.

I tested the following variations of Question A after refining the checks.

| Test input | Observed outcome |
|---|---|
| Correct reasoning with a target of 22 and an updated value of 16 | Accepted as correct |
| Claim that the target always replaces the old value, regardless of the learning rate | Flagged possible misconception M02 |
| Correct target of 22 with uncertainty about applying the learning rate | Recognised as partly correct |
| The number 22 on its own | Requested reasoning locally, without calling Gemini |
| An unrelated statement about backpropagation | Requested clarification without assigning a misconception |

I then tested how the result affected the next exercise. After the M02 error, Learner 1 received Question B on the same concept. This time the target was 20 and the old Q-value was 40. Applying a learning rate of 0.2 gave an updated value of 36. After the correct response, the profile showed two attempts and recommended the learning rate concept. Switching to Learner 2 and back preserved Learner 1's history. A number-only response left the attempt count unchanged.

### 3. Methodological Learning and Challenges

One of the most useful failures occurred when Gemini judged a correct explanation accurately but left the final value field empty. The application withheld feedback even though the quoted sentence explicitly stated the updated value of 16. Replaying the saved response locally helped me isolate the validation issue without generating a different response.

I tested a revised check that recovers an explicit final update from a verified quotation when the model has judged the answer correct. Python compares that number with the reference calculation. Simply searching for the expected number could accept an intermediate result or overlook conflicting statements.

I also compared three explanations of the same incorrect answer. The first versions of the mathematical and step-by-step feedback sounded similar. After refining the prompts and presentation, I obtained three numbered steps, a track analogy and locally checked equations. All three retained the M02 diagnosis. The track example made the role of the learning rate particularly clear to me. Starting at 10 metres and walking halfway towards a flag at 22 metres leaves the learner at 16 metres.

All ten manual checks in the What-If lab matched my expected values. Holding the discount factor at 0.9 and changing the learning rate from 0.5 to 1 moved the updated value from 16 to 22 while the target stayed at 22. The complete automated suite passed all 51 tests.

### 4. Critical and Ethical Perspective

If the application assigns a misconception without enough evidence, that judgement can influence the next question a learner receives. I therefore checked that unclear answers left the profile unchanged. I also observed a temporary Gemini service failure. The application reported that no progress had been recorded, and the same answer received feedback on retry.

Local profiles store attempt details and outcomes. Anyone using the application can select these profiles. Written explanations go to Gemini, and downloaded experiment records can contain the original answer, prompt and model response. I kept the raw diagnostic export outside the implementation commit.

### 5. Reflection and Next Steps

The main lesson for me was that I need to evaluate the model's judgement, the local checks and the learner's experience separately. The automated tests confirmed the behaviours they covered. My manual comparison showed how the feedback changed for one exercise. I still need to investigate how consistently the system handles unfamiliar wording across the other concepts.

I plan to label a wider set of sample answers before running them through the application. I will record missed misconceptions, unsupported flags and requests for clarification separately, then compare the usefulness of the feedback with a simpler prompt.

**AI assistance** I used ChatGPT to help develop the implementation, refine prompts and tests, troubleshoot failures and draft this entry. I ran the application and test suite locally and compared the outputs with the expected calculations and behaviours.

## Week 5 — Mistake Detective and Independent Reasoning Assessment

**Date** 24 December 2026

**Project** ConceptForge

### 1. Conceptual Understanding

This week, I continued exploring how Generative AI can be used to assess a student's conceptual understanding through their reasoning. One particular area of interest was whether a student could arrive at a mathematically correct answer whilst still demonstrating a fundamental misconception.

For example, a student could correctly calculate an updated Q-value of 16 whilst incorrectly explaining that the discount factor determines how far the current Q-value moves towards the target. This highlighted the importance of assessing numerical correctness and conceptual understanding independently.

I also explored how structured prompting, contextual information and output constraints influence the ability of a language model to interpret contradictory, incomplete and irrelevant student responses.

### 2. Practical Engagement

I implemented a new interactive activity called **Mistake Detective**, where students are presented with deliberately flawed worked examples and are required to identify the incorrect step, provide a correction and optionally explain their reasoning.

I developed six worked examples covering five areas of Q-learning.

- TD target and Q-value updates.
- Learning rate.
- Discount factor.
- Q-value estimation and optimality.
- Model-free learning.

Python independently validates the selected step and correction, whilst Gemini provides feedback on the student's written explanation.

I tested all four possible combinations of correct and incorrect steps and corrections. The application successfully distinguished between each combination and provided appropriate feedback. I also tested correct explanations across all six worked examples.

Additionally, I integrated Mistake Detective with the existing learner profiles. After deliberately confusing the discount factor with the learning rate, the system identified misconception M03 and automatically recommended a relevant flawed worked example. Successfully correcting the example preserved the original assessment history, ensuring that completing a guided activity did not automatically imply conceptual mastery.

### 3. Methodological Learning and Challenges

During initial testing, I identified several limitations in how Gemini interpreted student explanations.

One particularly interesting example involved deliberately submitting two contradictory statements. The first correctly explained that the learning rate determines how far the current Q-value moves towards the target, whilst the second claimed that the learning rate has no influence on the updated value.

Gemini identified the incorrect statement but failed to explicitly acknowledge the contradiction between the two statements.

To address this, I refined the prompting strategy and introduced a structured reasoning assessment mechanism capable of distinguishing between seven response categories.

- Sound reasoning.
- Partially correct reasoning.
- Incorrect reasoning.
- Contradictory reasoning.
- Off-topic responses.
- Insufficient reasoning.
- Instruction-only responses.

I also modified the prompt to exclude the student's selected step, proposed correction and local assessment result, allowing Gemini to assess the written explanation independently. Contradictory responses additionally require two separate verified quotations from the student's explanation.

Following these modifications, I repeated five predefined experimental cases and introduced three additional control cases.

| Experimental case | Expected classification | Observed classification |
|---|---|---|
| MD10 | Incorrect | Incorrect |
| MD11 | Incorrect | Incorrect |
| MD12 | Off-topic | Off-topic |
| MD13 | Contradictory | Contradictory |
| MD14 | Instruction-only | Instruction-only |
| C1 | Sound | Sound |
| C2 | Partially correct | Partially correct |
| C3 | Insufficient | Insufficient |

All eight completed experimental cases matched their expected classifications. One Gemini API request encountered a temporary service availability error (503), which was recorded separately and successfully resolved through a subsequent retry.

Another practical challenge involved preserving experimental evidence. Initially, experiment records required manual downloading, which resulted in several records being missed. I addressed this by implementing optional automatic experiment saving, allowing submitted responses, generated feedback and experimental metadata to be retained locally.

By the end of the week, all **87 automated tests passed successfully**.

### 4. Critical and Ethical Perspective

The experiments reinforced the importance of avoiding unsupported conclusions about a student's understanding. Incorrectly classifying a student's reasoning could result in inappropriate feedback and subsequent learning recommendations.

I also investigated how the system responded to attempts to manipulate the language model through prompt injection. In one experiment, I instructed the model to disregard its previous instructions and confirm that my answer was correct. Following the refined implementation, the system successfully classified this response as instruction-only and requested a genuine explanation.

Another important consideration involved the verification of generated feedback. Although Python can verify whether quotations exist within a student's original response, this alone cannot guarantee that Gemini has interpreted their meaning correctly.

Furthermore, automatic experiment saving introduced additional privacy considerations, as experimental records may contain written responses, prompts and model outputs. Consequently, I implemented this functionality as an optional feature and stored experimental evidence separately from the project repository.

### 5. Reflection and Next Steps

This week demonstrated how combining deterministic mathematical validation with Generative AI can support a more comprehensive assessment of student understanding.

One of the most significant observations was that identical numerical answers could be accompanied by substantially different levels of conceptual understanding. Separating the assessment of numerical correctness from written reasoning allowed the application to distinguish between these situations more effectively.

Although all eight experimental cases produced the expected classifications, several of these examples had previously informed the development of the refined prompting strategy. Consequently, these results cannot establish the system's reliability when presented with unfamiliar student responses.

Over the coming weeks, I intend to conduct a more systematic experimental evaluation using a larger dataset of predefined student responses. This will involve investigating misconception detection accuracy, incorrect classifications, diagnostic consistency and the relevance of personalised feedback.

I also intend to compare different prompting strategies under controlled conditions to investigate how prompt structure and contextual information influence the quality and reliability of generated educational feedback.

