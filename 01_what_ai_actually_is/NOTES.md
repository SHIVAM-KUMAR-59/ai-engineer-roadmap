# Machine Learning Fundamentals: A Practical Introduction

These notes cover the foundations needed. Topics **1–3 and 12 are intentionally brief**; extra attention is given to **loss functions, gradient descent, backpropagation, and embeddings**, because these ideas appear repeatedly in modern ML.

## Table of Contents

1. [What machine learning is](#1-what-machine-learning-is)
2. [Training vs. inference](#2-training-vs-inference)
3. [Supervised vs. unsupervised learning](#3-supervised-vs-unsupervised-learning)
4. [Vectors and dot products](#4-vectors-and-dot-products)
5. [Basic probability intuition](#5-basic-probability-intuition)
6. [A model as a function with adjustable parameters](#6-a-model-as-a-function-with-adjustable-parameters)
7. [Loss functions](#7-loss-functions-how-a-model-measures-how-wrong-it-is)
8. [Gradient descent](#8-gradient-descent-nudging-parameters-to-reduce-loss)
9. [Backpropagation](#9-backpropagation-how-neural-networks-calculate-gradients)
10. [Neurons and neural networks](#10-neurons-and-neural-networks)
11. [Activation functions](#11-activation-functions-why-they-exist)
12. [Overfitting, underfitting, and data splits](#12-overfitting-underfitting-and-data-splits)
13. [Embeddings](#13-embeddings-representing-things-as-vectors)
14. [How the ideas fit together](#14-how-the-ideas-fit-together)
15. [Quick glossary](#15-quick-glossary)

---

## 1. What machine learning is

**Machine learning (ML)** is a way to make software learn patterns from examples instead of relying only on rules written by a programmer.

- **Rule-based approach:** A developer writes explicit conditions, such as “if an email contains these words, mark it as spam.”
- **Machine-learning approach:** A model sees many emails labelled spam or not spam and learns patterns that help it classify new emails.

ML does not mean that a computer understands data exactly as a human does. It means a learning algorithm adjusts a model using data so the model can make useful predictions on new examples.

**Example:** Given historical house sizes and sale prices, a model can learn to estimate the price of a house it has not seen before.

## 2. Training vs. inference

These are the two main phases of using a model.

- **Training:** The model processes examples and adjusts its parameters to improve its predictions.
- **Inference:** The trained model uses its current parameters to make a prediction for new input.

**Example:** Training teaches a model from thousands of labelled house sales. Inference is using that model to estimate the price of one new house.

Training can be computationally expensive and may happen periodically. Inference happens whenever an application asks the model for an output.

## 3. Supervised vs. unsupervised learning

- **Supervised learning:** Examples include the desired answer, called a *label*. The model learns to predict labels from inputs. Examples: spam classification and house-price prediction.
- **Unsupervised learning:** The data has no supplied target labels for the task. The algorithm looks for structure or patterns, such as grouping similar customers.

A useful shortcut: supervised learning learns from **input–target pairs**; unsupervised learning looks for **structure in inputs**. Other learning paradigms, such as reinforcement learning, also exist.

## 4. Vectors and dot products

A **vector** is an ordered list of numbers. It can represent measurable features, a position, or a learned representation of an item.

For example:

`x = [2, 3, 4]`

This vector might represent three features of a house. A vector's numbers are called its *components* or *dimensions*.

### Dot product

The **dot product** multiplies corresponding components and adds the results:

`x · w = x₁w₁ + x₂w₂ + ... + xₙwₙ`

For example:

`[2, 3, 4] · [0.5, 1, 2] = (2 × 0.5) + (3 × 1) + (4 × 2) = 11`

In ML, a dot product often combines input features with learned weights to produce a score.

### Why it matters

- **Weights** determine how strongly each feature affects the score.
- A large positive weight makes a feature contribute more positively when its value is positive.
- A negative weight can make a feature reduce the score.
- The result is often combined with a bias and passed through another function.

The dot product is not itself a measure of similarity in every context. It can be used for similarity, but its magnitude also depends on vector lengths. Cosine similarity, for example, normalizes the dot product by both vector lengths.

## 5. Basic probability intuition

Probability describes uncertainty, with values from **0 to 1**:

- `0` means impossible under the modelled situation.
- `1` means certain.
- `0.7` means a 70% probability under the assumptions of the probability model.

Many ML classifiers produce scores that are converted into probability estimates. For example, a spam classifier might output:

- Spam: `0.92`
- Not spam: `0.08`

These numbers are useful only to the extent that the model is calibrated and the task is represented appropriately. A prediction of `0.92` does not guarantee the email is spam.

**Probability is not the same as confidence that a model is correct.** A model may output poorly calibrated probabilities or be confidently wrong on unfamiliar inputs.

## 6. A model as a function with adjustable parameters

A model maps an input to an output. We can write this abstractly as:

`ŷ = fθ(x)`

Where:

- `x`: Input data, such as house size.
- `ŷ` ("y-hat"): The model's prediction.
- `f`: The model's mathematical computation.
- `θ`: The model's adjustable parameters, such as weights and biases.

Consider a simple linear model:

`ŷ = wx + b`

If `x` is house size, `w` controls how the prediction changes with size, and `b` shifts the prediction up or down. Training adjusts `w` and `b` to make predictions fit the training examples better.

A neural network is a more complex function, but the central idea is the same: **input + parameters → prediction**.

## 7. Loss functions: how a model measures how wrong it is

A model needs a numerical signal to tell whether its predictions are good. A **loss function** compares predictions with the correct targets and returns a number. During training, the learning algorithm attempts to reduce this loss.

For a typical loss function, lower values indicate better agreement with the target. The exact meaning depends on the chosen loss and task.

### 7.1 Mean squared error (MSE)

MSE is commonly used for regression tasks, where the target is a number, such as a house price.

`L = (1/n) × Σ(ŷᵢ − yᵢ)²`

Where:

- `n`: Number of examples.
- `ŷᵢ`: Prediction for example `i`.
- `yᵢ`: Correct target.
- `(ŷᵢ − yᵢ)²`: Squared prediction error.

**Example:** Suppose the correct price is `200` and the model predicts `180`. The error is `-20`, and the squared error is `400`. If it predicts `190`, the squared error is `100`. MSE penalizes larger errors more heavily because the error is squared.

MSE is useful, but its sensitivity to large errors can be undesirable in some applications. Other regression losses, such as mean absolute error (MAE), may be more suitable.

### 7.2 Cross-entropy loss

Cross-entropy is widely used for classification. It penalizes a model when it assigns low probability to the correct class.

For a binary target \(y\in\{0,1\}\) and predicted probability \(p\) for class 1:

`L = −[y × log(p) + (1 − y) × log(1 − p)]`

Intuition:

- If the true class is `1` and the model predicts `p = 0.99`, the loss is small.
- If the true class is `1` and the model predicts `p = 0.01`, the loss is large.
- The model is penalized for being confidently wrong.

### 7.3 Loss versus metric

A **loss** is the objective used to guide learning. A **metric** is a measure used to assess performance, often in a way that is easier to interpret.

For example:
- Training loss: cross-entropy.
- Evaluation metric: accuracy, precision, recall, F1 score, or another task-specific measure.

They do not have to be the same. Accuracy counts correct classifications but does not reveal whether a model's probability estimates are good. Cross-entropy accounts for the probabilities assigned to the correct answers.

### 7.4 How loss fits into training

For each training batch, the model:

1. Makes predictions.
2. Compares predictions with targets using the loss function.
3. Calculates how the loss changes with model parameters.
4. Updates the parameters to try to lower the loss.

The loss function does **not** directly update the parameters. It provides the objective; gradient-based optimization uses information about how the loss changes to decide how to update parameters.

### 7.5 Important cautions

- A low training loss does not automatically mean the model generalizes well to new data.
- Loss values are meaningful relative to the loss function, task, data, and setup.
- Some problems require weighted losses or special objectives because different mistakes have different costs.
- A model can optimize the wrong objective very effectively if the loss does not reflect the real goal.

**Remember:** the loss answers, “How bad are these predictions according to the objective we chose?”

## 8. Gradient descent: nudging parameters to reduce loss

A model's parameters determine its predictions, and those predictions determine the loss. **Gradient descent** is an optimization method that updates parameters in a direction expected to reduce that loss.

Imagine standing on a hillside in fog and wanting to move downhill. You estimate the direction of the steepest descent nearby, take a step, then repeat. Gradient descent applies a similar idea to a mathematical loss surface.

### 8.1 The gradient

The **gradient** tells us how the loss changes as each parameter changes. For a single parameter \(w\), the gradient is the derivative:

`dL/dw`

- A positive derivative means increasing \(w\) slightly increases the loss locally.
- A negative derivative means increasing \(w\) slightly decreases the loss locally.
- A derivative near zero means the loss is locally quite flat with respect to that parameter.

For many parameters, the gradient is a vector containing a derivative for each parameter.

### 8.2 The update rule

A basic gradient-descent update is:

`θ_new = θ_old − η × ∇_θ L`

Where:

- `θ`: All trainable parameters.
- `L`: Loss.
- `∇_θ L`: Gradient of the loss with respect to the parameters.
- `η` (eta): The **learning rate**, which controls the step size.

The minus sign matters: we move opposite the gradient because the gradient points toward the direction of locally increasing loss.

### 8.3 A one-parameter example

Suppose:

`L(w) = (w − 3)²`

The loss is smallest at `w = 3`. Its derivative is:

`dL/dw = 2(w − 3)`

If `w = 1`, the derivative is `−4`. With learning rate `η = 0.1`:

`w_new = 1 − 0.1 × (−4) = 1.4`

The parameter moves from `1` toward `3`. Repeating the update moves it closer to the minimum, provided the learning rate is appropriate.

### 8.4 Choosing the learning rate

- **Too small:** learning can be very slow.
- **Too large:** updates may overshoot the minimum, oscillate, or diverge.
- **Reasonable:** updates make useful progress without becoming unstable.

Real neural-network training uses many parameters and a complicated loss surface, so choosing an effective learning rate is an important practical concern.

### 8.5 Batch, stochastic, and mini-batch gradient descent

- **Batch gradient descent:** calculates a gradient using the entire training set for each update.
- **Stochastic gradient descent (SGD):** updates using one training example at a time.
- **Mini-batch gradient descent:** updates using a small batch of examples.

Mini-batch training is common because it balances computational efficiency with frequent parameter updates. In practice, optimizers such as SGD with momentum and Adam modify the basic update strategy.

### 8.6 What gradient descent does not do

Gradient descent does not magically know the correct answer or guarantee the global best solution. It follows local gradient information. Training results depend on factors including initialization, data, model design, learning rate, optimizer, and the shape of the loss surface.

**Remember:** the gradient indicates which way the loss rises; gradient descent steps in the opposite direction.

## 9. Backpropagation: how neural networks calculate gradients

**Backpropagation** is an efficient method for calculating how the loss changes with every trainable parameter in a neural network. It applies the chain rule from calculus through the sequence of operations that produced the prediction.

Backpropagation and gradient descent are related, but they are not the same:

- **Backpropagation calculates gradients:** “How would the loss change if this weight changed slightly?”
- **The optimizer updates parameters:** “Given those gradients, how should the weights change?”

### 9.1 Forward pass

During a **forward pass**, the input travels through the network to produce a prediction.

For a simple network:

1. The input is received.
2. A layer combines inputs with weights and biases.
3. An activation function transforms the result.
4. Later layers process the intermediate values.
5. The final layer produces a prediction.
6. The loss function compares that prediction with the target.

### 9.2 Backward pass

During the **backward pass**, the network starts from the loss and works backward through the computations. The chain rule lets it determine how much each earlier operation contributed to the final loss.

Think of a chain of operations:

`x → a → h → ŷ → L`

To determine how the loss changes with an earlier value or parameter, the derivatives along the path are combined using the **chain rule**. For example:

`∂L/∂x = (∂L/∂ŷ) × (∂ŷ/∂h) × (∂h/∂a) × (∂a/∂x)`

This is a conceptual example of a single path; real networks can have many paths and parameters. Backpropagation efficiently reuses intermediate calculations instead of separately recomputing every derivative from scratch.

### 9.3 A simple intuition

Suppose a network predicts a house price that is too low. The loss is high. Backpropagation works backward to estimate how the weights and biases contributed to that error.

A weight's gradient might indicate:
- increasing the weight would increase the loss, so the optimizer should tend to decrease it; or
- increasing the weight would decrease the loss, so the optimizer should tend to increase it.

The exact direction depends on the current input, parameters, target, and network computation. There is no universal rule that a particular weight should always go up or down.

### 9.4 The training loop

A typical neural-network training step looks like this:

1. **Forward pass:** compute predictions.
2. **Loss:** compare predictions with targets.
3. **Backpropagation:** calculate gradients of the loss with respect to parameters.
4. **Optimizer step:** update parameters using those gradients.
5. Repeat over batches and training epochs.

An **epoch** is one pass through the training dataset. Training commonly uses many epochs, while monitoring validation performance to detect overfitting.

### 9.5 Why backpropagation matters

Modern neural networks can contain millions or billions of parameters. Backpropagation makes it practical to calculate gradients for large networks by systematically applying the chain rule and reusing computations.

It does not itself choose the learning rate, select the model, or update the weights. Those are separate parts of the training process.

**Remember:** forward pass makes a prediction; loss measures the error; backpropagation computes gradients; the optimizer updates parameters.

## 10. Neurons and neural networks

An artificial **neuron** is a small computation. It typically:
1. Takes input values.
2. Combines them using weights and a bias.
3. Applies an activation function.
4. Produces an output for the next computation.

A common form is:

`z = w · x + b`

`a = φ(z)`

Where:
- `x`: Input vector.
- `w`: Weight vector.
- `b`: Bias.
- `φ`: Activation function.

A **neural network** connects many such computations into layers:
- **Input layer:** receives features.
- **Hidden layers:** transform representations.
- **Output layer:** produces the final prediction or scores.

The name “neural network” is inspired by biological neurons, but artificial neurons are simplified mathematical operations rather than realistic models of the brain.

## 11. Activation functions why they exist

An activation function transforms a neuron's weighted input. Its most important role is to allow networks to represent **nonlinear** relationships.

Without nonlinear activations, stacking ordinary linear layers still produces an overall linear transformation. Such a network cannot represent many complex patterns, no matter how many of those linear layers are stacked.

Common activations:

- **ReLU:** \(\max(0,z)\). Returns zero for negative inputs and the input itself for positive inputs. Common in hidden layers.
- **Sigmoid:** maps a value to the range `(0, 1)`. Often used for a binary-classification probability output.
- **Tanh:** maps a value to `(-1, 1)`.
- **Softmax:** converts a vector of class scores into values that sum to 1, often used for mutually exclusive multiclass classification.

The right activation depends on the layer and task. For example, softmax outputs can be interpreted as class probabilities when used and trained appropriately, but calibration is not guaranteed.

## 12. Overfitting, underfitting, and data splits

### Overfitting vs. underfitting

- **Underfitting:** the model is too limited or insufficiently trained to capture useful patterns. It performs poorly even on training data.
- **Overfitting:** the model learns details specific to the training data, including noise, and performs worse on unseen data.
- **Good generalization:** the model performs well on new examples from the target setting.

### Train, validation, and test sets

- **Training set:** used to fit the model's parameters.
- **Validation set:** used to compare configurations, tune hyperparameters, and monitor generalization during development.
- **Test set:** held back for a final, relatively unbiased evaluation after model choices are settled.

Do not repeatedly tune a model against the test set; doing so leaks information from the test set into development decisions. Split data carefully when examples are related or ordered in time. For instance, time-series prediction often needs a chronological split rather than a random one.

## 13. Embeddings: representing things as vectors

An **embedding** is a vector representation of an item, such as a word, sentence, image, product, user, or code snippet. The vector is designed or learned so that useful properties of the item are represented numerically.

For example, a text embedding model might map these sentences to vectors:

- “A dog is playing in the park.”
- “A puppy runs outdoors.”
- “The stock market closed higher.”

The first two sentences are semantically related, so their embeddings may be closer together than either is to the third. This is an intended behavior, not a guarantee for every model or example.

### 13.1 Why embeddings are useful

Computers need numerical representations to perform many mathematical operations. Embeddings make it possible to compare items, group them, retrieve related content, or use them as inputs to downstream models.

Common uses include:
- **Semantic search:** retrieve passages by meaning, not only exact keyword matches.
- **Recommendations:** find items similar to a user's interests or to another item.
- **Clustering:** group items with similar representations.
- **Retrieval-augmented generation (RAG):** retrieve relevant documents to provide context to a language model.
- **Classification:** use embeddings as features for another model.

### 13.2 Similarity and distance

A common comparison method is **cosine similarity**:

**Cosine Similarity:**

`cosine_similarity(a, b) = (a · b) / (||a|| × ||b||)`

It measures the angle between two nonzero vectors. A value closer to `1` indicates similar directions; a value around `0` indicates orthogonal directions; and a value closer to `-1` indicates opposite directions. The exact interpretation depends on the embedding model and data.

Other systems use dot product or Euclidean distance. Which measure works best depends on how the embeddings were trained and whether the vectors are normalized. Follow the model or database's recommended similarity metric.

### 13.3 What does “close” mean?

An embedding does not automatically contain a universal, human-readable meaning for each dimension. One dimension is not necessarily “happiness” or “animalness.” Meaning is generally distributed across the vector, and its usefulness depends on the model's training objective and data.

Similarity is **model-dependent**:
- A general-purpose text embedding may group sentences by semantic meaning.
- A product embedding may be optimized for user behavior or purchase relevance.
- A code embedding may emphasize programming-language and functional similarities.

Embeddings can also reflect biases and gaps in their training data.

### 13.4 Embeddings in a semantic-search system

A simplified semantic-search workflow:

1. Split documents into chunks of useful size.
2. Convert each chunk into an embedding using an embedding model.
3. Store the vectors alongside chunk text and metadata in a vector index or database.
4. Convert the user's query into a vector using the compatible embedding model.
5. Search for vectors closest to the query vector.
6. Return the associated text, optionally reranking the results.
7. Use retrieved passages in the application or provide them as context to a language model.

The query and document embeddings should generally come from compatible models and settings. Chunking, metadata filters, retrieval metrics, and reranking can materially affect result quality.

### 13.5 Embeddings are not the same as a language model's answer

An embedding is a numerical representation, not a natural-language response. In a retrieval pipeline, embeddings help find relevant information; a separate model may then use that information to generate an answer.

**Remember:** an embedding turns an item into a vector that can be compared or used by other ML systems. “Similar vectors mean similar items” is useful only to the extent the embedding model has learned the kind of similarity you need.

## 14. How the ideas fit together

Here is the core training cycle:

1. Feed an input vector into a model.
2. The model combines input values with weights and biases and produces a prediction.
3. Calculate a loss by comparing the prediction with the target.
4. Use backpropagation to calculate gradients of the loss with respect to model parameters.
5. Use gradient descent or another optimizer to update the parameters.
6. Repeat across batches and epochs.
7. Evaluate on validation data and keep a final test set for final evaluation.
8. At inference time, use the trained model to predict for new inputs.

Embeddings fit into this picture as vector representations that can serve as model inputs, searchable items, or outputs from a learned representation model.

### One-line mental model

**Data → model prediction → loss → gradients (backpropagation) → parameter update (optimizer) → improved model.**

## 15. Quick glossary

| Term | Meaning |
|---|---|
| Feature | An input value used by a model |
| Label / target | The correct answer provided for a training example |
| Parameter | A learned value, such as a weight or bias |
| Hyperparameter | A configuration chosen outside ordinary parameter learning, such as learning rate |
| Prediction | The model's output for an input |
| Loss | A numerical measure of prediction error according to a chosen objective |
| Gradient | Derivatives describing how loss changes with parameters |
| Gradient descent | An optimization method that updates parameters opposite the gradient |
| Backpropagation | An efficient method for calculating gradients through a network |
| Epoch | One pass through the training dataset |
| Batch / mini-batch | Examples processed together for a training step |
| Inference | Using a trained model to make predictions |
| Generalization | Performance on relevant unseen data |
| Embedding | A vector representation of an item |
| Cosine similarity | A measure comparing the angle between two nonzero vectors |