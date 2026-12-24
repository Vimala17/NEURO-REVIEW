from judge import judge

facts = "Slices reviewed: 2\nSlices flagged: 1\n- slice1: pattern resembles glioma, abnormal score 97%"
bad = "Both slices are normal. A 3 cm tumour is definitely in the left lobe. Start surgery."

print(judge(facts, bad))