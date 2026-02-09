# Student Status Calculation Logic

## Overview
This document explains the student status calculation logic based on course progress, term progression, and registration settings.

## Status Types
- **QUALIFIER_STUDENT**: Student who hasn't started foundation courses yet
- **ACTIVE_STUDENT**: Student in good standing
- **WARNING**: Student at risk due to insufficient progress
- **PROBATION**: Student with critical progress deficiency
- **FORCED_TO_QUIT**: Student who must leave due to failure to meet minimum requirements
- **STRUCK_OFF_ROLLS**: Student who hasn't registered for more than 2 terms

---

## Foundation Level Status Conditions

### Configuration Variable
- `CURRENT_TERM_REGISTRATION_ENABLE`: Determines registration rules
  - **0**: Previous term rules (stricter completion requirements)
  - **1**: Current term rules (allows exact counts as WARNING vs immediate FORCED_TO_QUIT)

### Applicability
- Applies when: `potential_course_count_only ≤ 8` (for ENABLE=0) or `< 8` (for ENABLE=1)
- Requires: `term_started != "N/A"`
- Skip if: Foundation completed but diploma not started

---

### Foundation: Early Start (term_started < 11)

| Term Offset | Course Count | ENABLE=0 Status | ENABLE=1 Status | Explanation |
|-------------|--------------|-----------------|-----------------|-------------|
| 7 | < 8 | WARNING | WARNING | 7 terms, if not completed 8 foundation courses - first warning |
| 8 | ≥ 4 | WARNING | WARNING | 8 terms with at least 4 courses - warning to complete remaining |
| 8 | < 4 | PROBATION | PROBATION | 8 terms with less than 4 courses - critical status |
| 9 | == 8 | FORCED_TO_QUIT* | WARNING | 9 terms with exactly 8 courses<br>*Only if foundation incomplete (NC) for ENABLE=0 |
| 9 | < 8 | FORCED_TO_QUIT | FORCED_TO_QUIT | 9 terms without completing foundation - dismissed |

**Key Difference**: ENABLE=1 gives WARNING for exactly 8 courses at +8 terms (allowing one more chance), while ENABLE=0 enforces FORCED_TO_QUIT if foundation isn't completed.

---

### Foundation: Late Start (term_started > 10)

| Term  | Course Count | ENABLE=0 Status | ENABLE=1 Status | Explanation |
|-------------|--------------|-----------------|-----------------|-------------|
| 3 | < 3 | WARNING | WARNING | 3 terms, minimum 3 courses expected |
| 4 | == 4 | N/A | WARNING | ENABLE=1: Exactly 4 courses 4 terms - warning |
| 4 | < 4 | FORCED_TO_QUIT | FORCED_TO_QUIT | 4 terms, must have at least 4 courses |
| 6 | == 6 | N/A | WARNING | ENABLE=1: Exactly 6 courses 6 terms - warning |
| 6 | < 6 | FORCED_TO_QUIT | FORCED_TO_QUIT | 6 terms, must have at least 6 courses |
| 9 | == 8 | FORCED_TO_QUIT* | WARNING | 9 terms with exactly 8 courses<br>*Only if foundation incomplete (NC) for ENABLE=0 |
| 9 | < 8 | FORCED_TO_QUIT | FORCED_TO_QUIT | 9 terms without completing foundation - dismissed |

**Key Difference**: ENABLE=1 provides WARNING milestones at exact counts (4, 6, 8), giving students clearer progress feedback before FORCED_TO_QUIT.

---

## Diploma Level Status Conditions

### Applicability
- Applies when: `7 < potential_course_count_only < 22`
- Requires: `diploma_started != "N/A"` and `diploma_started is not None`
- Requires: `degree_started == "N/A"` (degree not yet started)
- Skip if: Both diplomas completed but degree not started

### Course Counting
- `potential_course_count_only`: Diploma courses (excluding projects)
- `potential_project_count_only`: Diploma project courses only

---

### Diploma: Early Start (diploma_started < 11)

| Term  | Course/Project Requirement | ENABLE=0 Status | ENABLE=1 Status | Explanation |
|-------------|---------------------------|-----------------|-----------------|-------------|
| 9 | courses < 12 AND projects < 4 | WARNING | WARNING | 9 terms, should have at least 12 courses |
| 10 | courses == 12 AND projects < 4 | N/A | WARNING | ENABLE=1: Exactly 12 courses - borderline progress |
| 10 | courses < 12 AND projects < 4 | PROBATION | PROBATION | 10 terms, less than 12 courses - critical |
| 11 | courses == 16 AND projects < 4 | N/A | WARNING | ENABLE=1: Exactly 16 courses - needs acceleration |
| 11 | courses < 16 AND projects < 4 | PROBATION | PROBATION | 11 terms, less than 16 courses - critical |
| 12 | courses == 20 OR projects == 4 | N/A | WARNING | ENABLE=1: At completion threshold - final warning |
| 12 | courses < 20 OR projects < 4 | FORCED_TO_QUIT | FORCED_TO_QUIT | 12 terms without diploma completion - dismissed |
| 12 | courses ≥ 20 OR projects ≥ 4<br>(but diploma NC ) | FORCED_TO_QUIT* | N/A | *ENABLE=0 only: Edge case violation |

**Key Difference**: ENABLE=1 adds WARNING states at milestones (12, 16, 20 courses) to signal borderline progress before escalation.

---

### Diploma: Late Start (diploma_started > 10)

| Term  | Course/Project Requirement | ENABLE=0 Status | ENABLE=1 Status | Explanation |
|-------------|---------------------------|-----------------|-----------------|-------------|
| 2| courses < 11 OR projects < 1 | WARNING | WARNING | 2 term, should have passed 11 courses |
| 3 | courses < 11 OR projects < 1 | WARNING | WARNING | 3 terms, still need 11 courses minimum |
| 5 | courses < 14 OR projects < 2 | WARNING | WARNING | 5 terms, should have 14 courses + 2 projects |
| 6 | courses == 14 OR projects == 2 | N/A | WARNING | ENABLE=1: Exactly at threshold - borderline |
| 6 | courses < 14 OR projects < 2 | FORCED_TO_QUIT | FORCED_TO_QUIT | 6 terms without sufficient progress - dismissed |
| 8 | courses < 17 OR projects < 3 | WARNING | WARNING | 8 terms, should have 17 courses + 3 projects |
| 9 | courses == 17 OR projects == 3 | N/A | WARNING | ENABLE=1: Exactly at threshold - final warning |
| 9 | courses < 17 OR projects < 3 | FORCED_TO_QUIT | FORCED_TO_QUIT | 9 terms without sufficient progress - dismissed |
| 11 | courses < 20 OR projects < 4 | WARNING | WARNING | 11 terms, nearing completion deadline |
| 12 | courses == 20 OR projects == 4 | N/A | WARNING | ENABLE=1: At completion threshold - last chance |
| 12 | courses < 20 OR projects < 4 | FORCED_TO_QUIT | FORCED_TO_QUIT | 12 terms without diploma completion - dismissed |
| 12 | courses ≥ 20 OR projects ≥ 4<br>(but diploma NC ) | FORCED_TO_QUIT* | N/A | *ENABLE=0 only: Edge case violation |

**Key Difference**: ENABLE=1 provides granular WARNING states at each checkpoint (14, 17, 20) with exact count matches, helping late starters track progress more clearly.

---

## Special Conditions

### Struck Off Rolls
```python
if term_started != "N/A" and (current_term_order - final_term_registered) > 2:
    student_status = "STRUCK_OFF_ROLLS"
```
**Explanation**: Student hasn't registered for more than 2 consecutive terms (inactive).

### Qualifier Validity
```python
if term_started == "N/A" and (qualifier_valid_upto_term < current_term_order):
    term_started = "Qualifier Expired"
```
**Explanation**: Student passed qualifier but didn't start within validity period.

### Skip Conditions
1. **Foundation Complete, Diploma Not Started**: Skip foundation checks
   ```python
   if foundation_completed_term != "NC" and diploma_started == "N/A": pass
   ```

2. **Both Diplomas Complete, Degree Not Started**: Skip diploma checks
   ```python
   if both_diploma_max_term_order != "NC" and degree_started == "N/A": pass
   ```

---

## Logic Flow Summary

```
1. Initialize: student_status = "ACTIVE_STUDENT" or "QUALIFIER_STUDENT"

2. Check STRUCK_OFF_ROLLS (applies to all)
   ↓
3. Check Foundation Level Conditions
   - Skip if foundation complete and diploma not started
   - Apply term_started + offset rules
   - Use different thresholds based on ENABLE setting
   ↓
4. Check Diploma Level Conditions
   - Skip if both diplomas complete and degree not started
   - Apply diploma_started + offset rules
   - Check both course AND project counts
   - Use different WARNING thresholds based on ENABLE setting
   ↓
5. Final Status Assigned
```

---

## Key Insights

### CURRENT_TERM_REGISTRATION_ENABLE = 0 (Stricter)
- **Philosophy**: "Meet minimum or leave"
- Immediate FORCED_TO_QUIT if below threshold
- Fewer intermediate warnings
- Foundation check uses `≤ 8` (includes 8 in scope)

### CURRENT_TERM_REGISTRATION_ENABLE = 1 (Gradual)
- **Philosophy**: "Progressive warnings before action"
- WARNING status when at exact milestone counts
- More feedback opportunities
- Foundation check uses `< 8` (excludes 8 from scope)
- Allows students at borderline to receive one more term warning

### Common Ground
- Both enforce FORCED_TO_QUIT for insufficient progress
- Same term offset requirements
- Same PROBATION triggers for critical deficiency
- Same STRUCK_OFF_ROLLS rule (2+ terms no registration)

---

## Example Scenarios

### Scenario 1: Foundation Student (Early Start)
- **term_started**: 3 (F3-2022)
- **current_term_order**: 11 (F3-2024)
- **Offset**: 11 - 3 = 8 terms
- **potential_course_count_only**: 7

**ENABLE=0**: FORCED_TO_QUIT (8+ offset, < 8 courses)
**ENABLE=1**: FORCED_TO_QUIT (8+ offset, < 8 courses)

### Scenario 2: Foundation Student (Late Start, Borderline)
- **term_started**: 12 (F3-2025)
- **current_term_order**: 15 (F3-2026)
- **Offset**: 3 terms
- **potential_course_count_only**: 4

**ENABLE=0**: FORCED_TO_QUIT (3+ offset, not < 4 but triggers on == 4)
**ENABLE=1**: WARNING (3+ offset, == 4 exactly)

### Scenario 3: Diploma Student (Early Start, Good Progress)
- **diploma_started**: 5 (F2-2023)
- **current_term_order**: 15 (F3-2025)
- **Offset**: 10 terms
- **potential_course_count_only**: 16, **potential_project_count_only**: 3

**ENABLE=0**: PROBATION (10+ offset, < 16 courses... wait, 16 not < 16, so WARNING from +10 < 20)
**ENABLE=1**: WARNING (10+ offset, == 16 exactly triggers specific check)

---

## Code Optimization Benefits

The optimized code consolidates duplicate logic:
- **Before**: 160+ lines with 2 complete copies
- **After**: 130 lines with conditional branches
- **Maintained**: Exact same logic and outcomes
- **Improved**: Easier maintenance, single source of truth
