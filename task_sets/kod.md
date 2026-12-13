# Код

Источник: MBPP (Mostly Basic Python Problems; Austin et al., 2021, Google Research), конфигурация `sanitized`, сплит `test`, ревизия `4bb6404fdc6c`, лицензия CC-BY-4.0. Условия задач и эталонные решения приведены как в датасете, на языке оригинала.

Отбор: seed 42; 75 случайных задач из 217, прошедших отбраковку из 257. Из них отброшено по автоматическим критериям: 2, по ручной проверке: 38. Ответы модели при отборе не использовались. Критерии и списки ID — в `selection_report.json`.

## Задача 01. Write a python function to remove first and last occurrence of a given character from the…

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function to remove first and last occurrence of a given character from the string.

Tests:

```python
assert remove_Occ("hello","l") == "heo"
assert remove_Occ("abcda","a") == "bcd"
assert remove_Occ("PHP","P") == "H"
```

**Ответ**

```python
def remove_Occ(s,ch): 
    for i in range(len(s)): 
        if (s[i] == ch): 
            s = s[0 : i] + s[i + 1:] 
            break
    for i in range(len(s) - 1,-1,-1):  
        if (s[i] == ch): 
            s = s[0 : i] + s[i + 1:] 
            break
    return s
```

Источник: MBPP `sanitized/test`, task_id 11, идентификатор `mbpp-011`.

## Задача 02. Write a function that returns the perimeter of a square given its side length as input.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function that returns the perimeter of a square given its side length as input.

Tests:

```python
assert square_perimeter(10)==40
assert square_perimeter(5)==20
assert square_perimeter(4)==16
```

**Ответ**

```python
def square_perimeter(a):
  perimeter=4*a
  return perimeter
```

Источник: MBPP `sanitized/test`, task_id 17, идентификатор `mbpp-017`.

## Задача 03. Write a function to check if the given number is woodball or not.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to check if the given number is woodball or not.

Tests:

```python
assert is_woodall(383) == True
assert is_woodall(254) == False
assert is_woodall(200) == False
```

**Ответ**

```python
def is_woodall(x): 
	if (x % 2 == 0): 
		return False
	if (x == 1): 
		return True
	x = x + 1 
	p = 0
	while (x % 2 == 0): 
		x = x/2
		p = p + 1
		if (p == x): 
			return True
	return False
```

Источник: MBPP `sanitized/test`, task_id 20, идентификатор `mbpp-020`.

## Задача 04. Write a python function to check if a given number is one less than twice its reverse.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function to check if a given number is one less than twice its reverse.

Tests:

```python
assert check(70) == False
assert check(23) == False
assert check(73) == True
```

**Ответ**

```python
def rev(num):    
    rev_num = 0
    while (num > 0):  
        rev_num = (rev_num * 10 + num % 10) 
        num = num // 10  
    return rev_num  
def check(n):    
    return (2 * rev(n) == n + 1)
```

Источник: MBPP `sanitized/test`, task_id 56, идентификатор `mbpp-056`.

## Задача 05. Write a python function to count the number of substrings with the sum of digits equal to…

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function to count the number of substrings with the sum of digits equal to their length.

Tests:

```python
assert count_Substrings('112112') == 6
assert count_Substrings('111') == 6
assert count_Substrings('1101112') == 12
```

**Ответ**

```python
from collections import defaultdict
def count_Substrings(s):
    n = len(s)
    count,sum = 0,0
    mp = defaultdict(lambda : 0)
    mp[0] += 1
    for i in range(n):
        sum += ord(s[i]) - ord('0')
        count += mp[sum - (i + 1)]
        mp[sum - (i + 1)] += 1
    return count
```

Источник: MBPP `sanitized/test`, task_id 61, идентификатор `mbpp-061`.

## Задача 06. Write a function to sort a list of tuples using the second value of each tuple.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to sort a list of tuples using the second value of each tuple.

Tests:

```python
assert subject_marks([('English', 88), ('Science', 90), ('Maths', 97), ('Social sciences', 82)])==[('Social sciences', 82), ('English', 88), ('Science', 90), ('Maths', 97)]
assert subject_marks([('Telugu',49),('Hindhi',54),('Social',33)])==([('Social',33),('Telugu',49),('Hindhi',54)])
assert subject_marks([('Physics',96),('Chemistry',97),('Biology',45)])==([('Biology',45),('Physics',96),('Chemistry',97)])
```

**Ответ**

```python
def subject_marks(subjectmarks):
#subject_marks = [('English', 88), ('Science', 90), ('Maths', 97), ('Social sciences', 82)])
 subjectmarks.sort(key = lambda x: x[1])
 return subjectmarks
```

Источник: MBPP `sanitized/test`, task_id 64, идентификатор `mbpp-064`.

## Задача 07. Write a function to find the number of ways to partition a set of Bell numbers.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to find the number of ways to partition a set of Bell numbers.

Tests:

```python
assert bell_number(2)==2
assert bell_number(10)==115975
assert bell_number(56)==6775685320645824322581483068371419745979053216268760300
```

**Ответ**

```python
def bell_number(n):   
    bell = [[0 for i in range(n+1)] for j in range(n+1)] 
    bell[0][0] = 1
    for i in range(1, n+1): 
        bell[i][0] = bell[i-1][i-1]  
        for j in range(1, i+1): 
            bell[i][j] = bell[i-1][j-1] + bell[i][j-1]   
    return bell[n][0]
```

Источник: MBPP `sanitized/test`, task_id 67, идентификатор `mbpp-067`.

## Задача 08. Write a python function to check whether the given array is monotonic or not.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function to check whether the given array is monotonic or not.

Tests:

```python
assert is_Monotonic([6, 5, 4, 4]) == True
assert is_Monotonic([1, 2, 2, 3]) == True
assert is_Monotonic([1, 3, 2]) == False
```

**Ответ**

```python
def is_Monotonic(A): 
    return (all(A[i] <= A[i + 1] for i in range(len(A) - 1)) or
            all(A[i] >= A[i + 1] for i in range(len(A) - 1)))
```

Источник: MBPP `sanitized/test`, task_id 68, идентификатор `mbpp-068`.

## Задача 09. Write a function to check whether it follows the sequence given in the patterns array.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to check whether it follows the sequence given in the patterns array.

Tests:

```python
assert is_samepatterns(["red","green","green"], ["a", "b", "b"])==True
assert is_samepatterns(["red","green","greenn"], ["a","b","b"])==False
assert is_samepatterns(["red","green","greenn"], ["a","b"])==False
```

**Ответ**

```python
def is_samepatterns(colors, patterns):    
    if len(colors) != len(patterns):
        return False    
    sdict = {}
    pset = set()
    sset = set()    
    for i in range(len(patterns)):
        pset.add(patterns[i])
        sset.add(colors[i])
        if patterns[i] not in sdict.keys():
            sdict[patterns[i]] = []

        keys = sdict[patterns[i]]
        keys.append(colors[i])
        sdict[patterns[i]] = keys

    if len(pset) != len(sset):
        return False   

    for values in sdict.values():

        for i in range(len(values) - 1):
            if values[i] != values[i+1]:
                return False

    return True
```

Источник: MBPP `sanitized/test`, task_id 74, идентификатор `mbpp-074`.

## Задача 10. Write a function to find tuples which have all elements divisible by k from the given…

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to find tuples which have all elements divisible by k from the given list of tuples.

Tests:

```python
assert find_tuples([(6, 24, 12), (7, 9, 6), (12, 18, 21)], 6) == [(6, 24, 12)]
assert find_tuples([(5, 25, 30), (4, 2, 3), (7, 8, 9)], 5) == [(5, 25, 30)]
assert find_tuples([(7, 9, 16), (8, 16, 4), (19, 17, 18)], 4) == [(8, 16, 4)]
```

**Ответ**

```python
def find_tuples(test_list, K):
  res = [sub for sub in test_list if all(ele % K == 0 for ele in sub)]
  return res
```

Источник: MBPP `sanitized/test`, task_id 75, идентификатор `mbpp-075`.

## Задача 11. Write a function to find the nth number in the newman conway sequence.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to find the nth number in the newman conway sequence.

Tests:

```python
assert sequence(10) == 6
assert sequence(2) == 1
assert sequence(3) == 2
```

**Ответ**

```python
def sequence(n): 
	if n == 1 or n == 2: 
		return 1
	else: 
		return sequence(sequence(n-1)) + sequence(n-sequence(n-1))
```

Источник: MBPP `sanitized/test`, task_id 84, идентификатор `mbpp-084`.

## Задача 12. Write a function to find the closest smaller number than n.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to find the closest smaller number than n.

Tests:

```python
assert closest_num(11) == 10
assert closest_num(7) == 6
assert closest_num(12) == 11
```

**Ответ**

```python
def closest_num(N):
  return (N - 1)
```

Источник: MBPP `sanitized/test`, task_id 89, идентификатор `mbpp-089`.

## Задача 13. Write a function to calculate the value of 'a' to the power 'b'.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to calculate the value of 'a' to the power 'b'.

Tests:

```python
assert power(3,4) == 81
assert power(2,3) == 8
assert power(5,5) == 3125
```

**Ответ**

```python
def power(a,b):
	if b==0:
		return 1
	elif a==0:
		return 0
	elif b==1:
		return a
	else:
		return a*power(a,b-1)
```

Источник: MBPP `sanitized/test`, task_id 93, идентификатор `mbpp-093`.

## Задача 14. Write a python function to find the number of divisors of a given integer.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function to find the number of divisors of a given integer.

Tests:

```python
assert divisor(15) == 4
assert divisor(12) == 6
assert divisor(9) == 3
```

**Ответ**

```python
def divisor(n):
  for i in range(n):
    x = len([i for i in range(1,n+1) if not n % i])
  return x
```

Источник: MBPP `sanitized/test`, task_id 96, идентификатор `mbpp-096`.

## Задача 15. Write a function to find frequency of each element in a flattened list of lists, returned…

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to find frequency of each element in a flattened list of lists, returned in a dictionary.

Tests:

```python
assert frequency_lists([[1, 2, 3, 2], [4, 5, 6, 2], [7, 8, 9, 5]])=={1: 1, 2: 3, 3: 1, 4: 1, 5: 2, 6: 1, 7: 1, 8: 1, 9: 1}
assert frequency_lists([[1,2,3,4],[5,6,7,8],[9,10,11,12]])=={1: 1, 2: 1, 3: 1, 4: 1, 5: 1, 6: 1, 7: 1, 8: 1, 9: 1,10:1,11:1,12:1}
assert frequency_lists([[20,30,40,17],[18,16,14,13],[10,20,30,40]])=={20:2,30:2,40:2,17: 1,18:1, 16: 1,14: 1,13: 1, 10: 1}
```

**Ответ**

```python
def frequency_lists(list1):
    list1 = [item for sublist in list1 for item in sublist]
    dic_data = {}
    for num in list1:
        if num in dic_data.keys():
            dic_data[num] += 1
        else:
            key = num
            value = 1
            dic_data[key] = value
    return dic_data
```

Источник: MBPP `sanitized/test`, task_id 97, идентификатор `mbpp-097`.

## Задача 16. Write a function to find the Eulerian number a(n, m).

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to find the Eulerian number a(n, m).

Tests:

```python
assert eulerian_num(3, 1) == 4
assert eulerian_num(4, 1) == 11
assert eulerian_num(5, 3) == 26
```

**Ответ**

```python
def eulerian_num(n, m): 
	if (m >= n or n == 0): 
		return 0 
	if (m == 0): 
		return 1 
	return ((n - m) * eulerian_num(n - 1, m - 1) +(m + 1) * eulerian_num(n - 1, m))
```

Источник: MBPP `sanitized/test`, task_id 103, идентификатор `mbpp-103`.

## Задача 17. Write a python function to count true booleans in the given list.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function to count true booleans in the given list.

Tests:

```python
assert count([True,False,True]) == 2
assert count([False,False]) == 0
assert count([True,True,True]) == 3
```

**Ответ**

```python
def count(lst):   
    return sum(lst)
```

Источник: MBPP `sanitized/test`, task_id 105, идентификатор `mbpp-105`.

## Задача 18. Write a function to check whether all dictionaries in a list are empty or not.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to check whether all dictionaries in a list are empty or not.

Tests:

```python
assert empty_dit([{},{},{}])==True
assert empty_dit([{1,2},{},{}])==False
assert empty_dit({})==True
```

**Ответ**

```python
def empty_dit(list1):
 empty_dit=all(not d for d in list1)
 return empty_dit
```

Источник: MBPP `sanitized/test`, task_id 115, идентификатор `mbpp-115`.

## Задача 19. Write a function to convert a string to a list of strings split on the space character.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to convert a string to a list of strings split on the space character.

Tests:

```python
assert string_to_list("python programming")==['python','programming']
assert string_to_list("lists tuples strings")==['lists','tuples','strings']
assert string_to_list("write a program")==['write','a','program']
```

**Ответ**

```python
def string_to_list(string): 
    lst = list(string.split(" ")) 
    return lst
```

Источник: MBPP `sanitized/test`, task_id 118, идентификатор `mbpp-118`.

## Задача 20. Write a function to sum all amicable numbers from 1 to a specified number.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to sum all amicable numbers from 1 to a specified number.

Tests:

```python
assert amicable_numbers_sum(999)==504
assert amicable_numbers_sum(9999)==31626
assert amicable_numbers_sum(99)==0
```

**Ответ**

```python
def amicable_numbers_sum(limit):
    if not isinstance(limit, int):
        return "Input is not an integer!"
    if limit < 1:
        return "Input must be bigger than 0!"
    amicables = set()
    for num in range(2, limit+1):
        if num in amicables:
            continue
        sum_fact = sum([fact for fact in range(1, num) if num % fact == 0])
        sum_fact2 = sum([fact for fact in range(1, sum_fact) if sum_fact % fact == 0])
        if num == sum_fact2 and num != sum_fact:
            amicables.add(num)
            amicables.add(sum_fact2)
    return sum(amicables)
```

Источник: MBPP `sanitized/test`, task_id 123, идентификатор `mbpp-123`.

## Задача 21. Write a function to multiply two integers.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to multiply two integers.

Tests:

```python
assert multiply_int(10,20)==200
assert multiply_int(5,10)==50
assert multiply_int(4,8)==32
```

**Ответ**

```python
def multiply_int(x, y):
    if y < 0:
        return -multiply_int(x, -y)
    elif y == 0:
        return 0
    elif y == 1:
        return x
    else:
        return x + multiply_int(x, y - 1)
```

Источник: MBPP `sanitized/test`, task_id 127, идентификатор `mbpp-127`.

## Задача 22. Write a python function to reverse only the vowels of a given string (where y is not a…

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function to reverse only the vowels of a given string (where y is not a vowel).

Tests:

```python
assert reverse_vowels("Python") == "Python"
assert reverse_vowels("USA") == "ASU"
assert reverse_vowels("ab") == "ab"
```

**Ответ**

```python
def reverse_vowels(str1):
	vowels = ""
	for char in str1:
		if char in "aeiouAEIOU":
			vowels += char
	result_string = ""
	for char in str1:
		if char in "aeiouAEIOU":
			result_string += vowels[-1]
			vowels = vowels[:-1]
		else:
			result_string += char
	return result_string
```

Источник: MBPP `sanitized/test`, task_id 131, идентификатор `mbpp-131`.

## Задача 23. Write a function to find the ratio of zeroes to non-zeroes in an array of integers.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to find the ratio of zeroes to non-zeroes in an array of integers.

Tests:

```python
assert math.isclose(zero_count([0, 1, 2, -1, -5, 6, 0, -3, -2, 3, 4, 6, 8]), 0.181818, rel_tol=0.001)
assert math.isclose(zero_count([2, 1, 2, -1, -5, 6, 4, -3, -2, 3, 4, 6, 8]), 0.00, rel_tol=0.001)
assert math.isclose(zero_count([2, 4, -6, -9, 11, -12, 14, -5, 17]), 0.00, rel_tol=0.001)
```

**Ответ**

```python
from array import array
def zero_count(nums):
    n = len(nums)
    n1 = 0
    for x in nums:
        if x == 0:
            n1 += 1
        else:
          None
    return n1/(n-n1)
```

Источник: MBPP `sanitized/test`, task_id 137, идентификатор `mbpp-137`, импорты для тестов: import math.

## Задача 24. Write a function to flatten the list of lists into a single set of numbers.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to flatten the list of lists into a single set of numbers.

Tests:

```python
assert set(extract_singly([(3, 4, 5), (4, 5, 7), (1, 4)])) == set([3, 4, 5, 7, 1])
assert set(extract_singly([(1, 2, 3), (4, 2, 3), (7, 8)])) == set([1, 2, 3, 4, 7, 8])
assert set(extract_singly([(7, 8, 9), (10, 11, 12), (10, 11)])) == set([7, 8, 9, 10, 11, 12])
```

**Ответ**

```python
def extract_singly(test_list):
  res = []
  temp = set()
  for inner in test_list:
    for ele in inner:
      if not ele in temp:
        temp.add(ele)
        res.append(ele)
  return (res)
```

Источник: MBPP `sanitized/test`, task_id 140, идентификатор `mbpp-140`.

## Задача 25. Write a function to sort a list of elements.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to sort a list of elements.

Tests:

```python
assert pancake_sort([15, 79, 25, 38, 69]) == [15, 25, 38, 69, 79]
assert pancake_sort([98, 12, 54, 36, 85]) == [12, 36, 54, 85, 98]
assert pancake_sort([41, 42, 32, 12, 23]) == [12, 23, 32, 41, 42]
```

**Ответ**

```python
def pancake_sort(nums):
    arr_len = len(nums)
    while arr_len > 1:
        mi = nums.index(max(nums[0:arr_len]))
        nums = nums[mi::-1] + nums[mi+1:len(nums)]
        nums = nums[arr_len-1::-1] + nums[arr_len:len(nums)]
        arr_len -= 1
    return nums
```

Источник: MBPP `sanitized/test`, task_id 141, идентификатор `mbpp-141`.

## Задача 26. Write a function to count the number of characters in a string that occur at the same…

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to count the number of characters in a string that occur at the same position in the string as in the English alphabet (case insensitive).

Tests:

```python
assert count_char_position("xbcefg") == 2
assert count_char_position("ABcED") == 3
assert count_char_position("AbgdeF") == 5
```

**Ответ**

```python
def count_char_position(str1): 
    count_chars = 0
    for i in range(len(str1)):
        if ((i == ord(str1[i]) - ord('A')) or 
            (i == ord(str1[i]) - ord('a'))): 
            count_chars += 1
    return count_chars
```

Источник: MBPP `sanitized/test`, task_id 165, идентификатор `mbpp-165`.

## Задача 27. Write a function to find the perimeter of a regular pentagon from the length of its sides.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to find the perimeter of a regular pentagon from the length of its sides.

Tests:

```python
assert perimeter_pentagon(5) == 25
assert perimeter_pentagon(10) == 50
assert perimeter_pentagon(15) == 75
```

**Ответ**

```python
import math
def perimeter_pentagon(a):
  perimeter=(5*a)
  return perimeter
```

Источник: MBPP `sanitized/test`, task_id 171, идентификатор `mbpp-171`.

## Задача 28. Write a function to count the number of occurence of the string 'std' in a given string.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to count the number of occurence of the string 'std' in a given string.

Tests:

```python
assert count_occurance("letstdlenstdporstd") == 3
assert count_occurance("truststdsolensporsd") == 1
assert count_occurance("makestdsostdworthit") == 2
assert count_occurance("stds") == 1
assert count_occurance("") == 0
```

**Ответ**

```python
def count_occurance(s):
  count = 0
  for i in range(len(s) - 2):
    if (s[i] == 's' and s[i+1] == 't' and s[i+2] == 'd'):
      count = count + 1
  return count
```

Источник: MBPP `sanitized/test`, task_id 172, идентификатор `mbpp-172`.

## Задача 29. Write a function that takes in a sorted array, its length (n), and an element and returns…

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function that takes in a sorted array, its length (n), and an element and returns whether the element is the majority element in the given sorted array. (The majority element is the element that occurs more than n/2 times.)

Tests:

```python
assert is_majority([1, 2, 3, 3, 3, 3, 10], 7, 3) == True
assert is_majority([1, 1, 2, 4, 4, 4, 6, 6], 8, 4) == False
assert is_majority([1, 1, 1, 2, 2], 5, 1) == True
assert is_majority([1, 1, 2, 2], 5, 1) == False
```

**Ответ**

```python
def is_majority(arr, n, x):
	i = binary_search(arr, 0, n-1, x)
	if i == -1:
		return False
	if ((i + n//2) <= (n -1)) and arr[i + n//2] == x:
		return True
	else:
		return False
def binary_search(arr, low, high, x):
	if high >= low:
		mid = (low + high)//2 
		if (mid == 0 or x > arr[mid-1]) and (arr[mid] == x):
			return mid
		elif x > arr[mid]:
			return binary_search(arr, (mid + 1), high, x)
		else:
			return binary_search(arr, low, (mid -1), x)
	return -1
```

Источник: MBPP `sanitized/test`, task_id 223, идентификатор `mbpp-223`.

## Задача 30. Write a python function to count the number of set bits (binary digits with value 1) in a…

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function to count the number of set bits (binary digits with value 1) in a given number.

Tests:

```python
assert count_Set_Bits(2) == 1
assert count_Set_Bits(4) == 1
assert count_Set_Bits(6) == 2
```

**Ответ**

```python
def count_Set_Bits(n): 
    count = 0
    while (n): 
        count += n & 1
        n >>= 1
    return count
```

Источник: MBPP `sanitized/test`, task_id 224, идентификатор `mbpp-224`.

## Задача 31. Write a python function to remove the characters which have odd index values of a given…

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function to remove the characters which have odd index values of a given string.

Tests:

```python
assert odd_values_string('abcdef') == 'ace'
assert odd_values_string('python') == 'pto'
assert odd_values_string('data') == 'dt'
assert odd_values_string('lambs') == 'lms'
```

**Ответ**

```python
def odd_values_string(str):
  result = "" 
  for i in range(len(str)):
    if i % 2 == 0:
      result = result + str[i]
  return result
```

Источник: MBPP `sanitized/test`, task_id 226, идентификатор `mbpp-226`.

## Задача 32. Write a function that takes in a string and character, replaces blank spaces in the…

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function that takes in a string and character, replaces blank spaces in the string with the character, and returns the string.

Tests:

```python
assert replace_blank("hello people",'@')==("hello@people")
assert replace_blank("python program language",'$')==("python$program$language")
assert replace_blank("blank space","-")==("blank-space")
```

**Ответ**

```python
def replace_blank(str1,char):
 str2 = str1.replace(' ', char)
 return str2
```

Источник: MBPP `sanitized/test`, task_id 230, идентификатор `mbpp-230`.

## Задача 33. Write a python function to count the number of non-empty substrings of a given string.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function to count the number of non-empty substrings of a given string.

Tests:

```python
assert number_of_substrings("abc") == 6
assert number_of_substrings("abcd") == 10
assert number_of_substrings("abcde") == 15
```

**Ответ**

```python
def number_of_substrings(str): 
	str_len = len(str); 
	return int(str_len * (str_len + 1) / 2);
```

Источник: MBPP `sanitized/test`, task_id 238, идентификатор `mbpp-238`.

## Задача 34. Write a function that takes in two lists and replaces the last element of the first list…

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function that takes in two lists and replaces the last element of the first list with the elements of the second list.

Tests:

```python
assert replace_list([1, 3, 5, 7, 9, 10],[2, 4, 6, 8])==[1, 3, 5, 7, 9, 2, 4, 6, 8]
assert replace_list([1,2,3,4,5],[5,6,7,8])==[1,2,3,4,5,6,7,8]
assert replace_list(["red","blue","green"],["yellow"])==["red","blue","yellow"]
```

**Ответ**

```python
def replace_list(list1,list2):
 list1[-1:] = list2
 replace_list=list1
 return replace_list
```

Источник: MBPP `sanitized/test`, task_id 240, идентификатор `mbpp-240`.

## Задача 35. Write a function to count the total number of characters in a string.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to count the total number of characters in a string.

Tests:

```python
assert count_charac("python programming")==18
assert count_charac("language")==8
assert count_charac("words")==5
```

**Ответ**

```python
def count_charac(str1):
 total = 0
 for i in str1:
    total = total + 1
 return total
```

Источник: MBPP `sanitized/test`, task_id 242, идентификатор `mbpp-242`.

## Задача 36. Write a python function to convert complex numbers to polar coordinates.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function to convert complex numbers to polar coordinates.

Tests:

```python
assert convert(1) == (1.0, 0.0)
assert convert(4) == (4.0,0.0)
assert convert(5) == (5.0,0.0)
```

**Ответ**

```python
import cmath  
def convert(numbers):    
  num = cmath.polar(numbers)  
  return (num)
```

Источник: MBPP `sanitized/test`, task_id 252, идентификатор `mbpp-252`.

## Задача 37. Write a python function that returns the number of integer elements in a given list.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function that returns the number of integer elements in a given list.

Tests:

```python
assert count_integer([1,2,'abc',1.2]) == 2
assert count_integer([1,2,3]) == 3
assert count_integer([1,1.2,4,5.1]) == 2
```

**Ответ**

```python
def count_integer(list1):
    ctr = 0
    for i in list1:
        if isinstance(i, int):
            ctr = ctr + 1
    return ctr
```

Источник: MBPP `sanitized/test`, task_id 253, идентификатор `mbpp-253`.

## Задача 38. Write a python function that takes in a non-negative number and returns the number of…

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function that takes in a non-negative number and returns the number of prime numbers less than the given non-negative number.

Tests:

```python
assert count_Primes_nums(5) == 2
assert count_Primes_nums(10) == 4
assert count_Primes_nums(100) == 25
```

**Ответ**

```python
def count_Primes_nums(n):
    ctr = 0
    for num in range(n):
        if num <= 1:
            continue
        for i in range(2,num):
            if (num % i) == 0:
                break
        else:
            ctr += 1
    return ctr
```

Источник: MBPP `sanitized/test`, task_id 256, идентификатор `mbpp-256`.

## Задача 39. Write a function that takes in a list and an integer L and splits the given list into two…

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function that takes in a list and an integer L and splits the given list into two parts where the length of the first part of the list is L, and returns the resulting lists in a tuple.

Tests:

```python
assert split_two_parts([1,1,2,3,4,4,5,1],3)==([1, 1, 2], [3, 4, 4, 5, 1])
assert split_two_parts(['a', 'b', 'c', 'd'],2)==(['a', 'b'], ['c', 'd'])
assert split_two_parts(['p', 'y', 't', 'h', 'o', 'n'],4)==(['p', 'y', 't', 'h'], ['o', 'n'])
```

**Ответ**

```python
def split_two_parts(list1, L):
    return list1[:L], list1[L:]
```

Источник: MBPP `sanitized/test`, task_id 262, идентификатор `mbpp-262`.

## Задача 40. Write a python function that takes in an integer n and finds the sum of the first n even…

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function that takes in an integer n and finds the sum of the first n even natural numbers that are raised to the fifth power.

Tests:

```python
assert even_Power_Sum(2) == 1056
assert even_Power_Sum(3) == 8832
assert even_Power_Sum(1) == 32
```

**Ответ**

```python
def even_Power_Sum(n): 
    sum = 0; 
    for i in range(1,n+1): 
        j = 2*i; 
        sum = sum + (j*j*j*j*j); 
    return sum;
```

Источник: MBPP `sanitized/test`, task_id 271, идентификатор `mbpp-271`.

## Задача 41. Write a function that takes in the radius and height of a cylinder and returns the the…

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function that takes in the radius and height of a cylinder and returns the the volume.

Tests:

```python
assert math.isclose(volume_cylinder(10,5), 1570.7500000000002, rel_tol=0.001)
assert math.isclose(volume_cylinder(4,5), 251.32000000000002, rel_tol=0.001)
assert math.isclose(volume_cylinder(4,10), 502.64000000000004, rel_tol=0.001)
```

**Ответ**

```python
def volume_cylinder(r,h):
  volume=3.1415*r*r*h
  return volume
```

Источник: MBPP `sanitized/test`, task_id 276, идентификатор `mbpp-276`, импорты для тестов: import math.

## Задача 42. Write a function to find the number of elements that occurs before the tuple element in…

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to find the number of elements that occurs before the tuple element in the given tuple.

Tests:

```python
assert count_first_elements((1, 5, 7, (4, 6), 10) ) == 3
assert count_first_elements((2, 9, (5, 7), 11) ) == 2
assert count_first_elements((11, 15, 5, 8, (2, 3), 8) ) == 4
```

**Ответ**

```python
def count_first_elements(test_tup):
  for count, ele in enumerate(test_tup):
    if isinstance(ele, tuple):
      break
  return (count)
```

Источник: MBPP `sanitized/test`, task_id 278, идентификатор `mbpp-278`.

## Задача 43. Write a function to find the nth decagonal number.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to find the nth decagonal number.

Tests:

```python
assert is_num_decagonal(3) == 27
assert is_num_decagonal(7) == 175
assert is_num_decagonal(10) == 370
```

**Ответ**

```python
def is_num_decagonal(n): 
	return 4 * n * n - 3 * n
```

Источник: MBPP `sanitized/test`, task_id 279, идентификатор `mbpp-279`.

## Задача 44. Write a python function to check if the elements of a given list are unique or not.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function to check if the elements of a given list are unique or not.

Tests:

```python
assert all_unique([1,2,3]) == True
assert all_unique([1,2,1,2]) == False
assert all_unique([1,2,3,4,5]) == True
```

**Ответ**

```python
def all_unique(test_list):
    if len(test_list) > len(set(test_list)):
        return False
    return True
```

Источник: MBPP `sanitized/test`, task_id 281, идентификатор `mbpp-281`.

## Задача 45. Write a function to find the largest sum of a contiguous array in the modified array…

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to find the largest sum of a contiguous array in the modified array which is formed by repeating the given array k times.

Tests:

```python
assert max_sub_array_sum_repeated([10, 20, -30, -1], 4, 3) == 30
assert max_sub_array_sum_repeated([-1, 10, 20], 3, 2) == 59
assert max_sub_array_sum_repeated([-1, -2, -3], 3, 3) == -1
```

**Ответ**

```python
def max_sub_array_sum_repeated(a, n, k): 
	max_so_far = -2147483648
	max_ending_here = 0
	for i in range(n*k): 
		max_ending_here = max_ending_here + a[i%n] 
		if (max_so_far < max_ending_here): 
			max_so_far = max_ending_here 
		if (max_ending_here < 0): 
			max_ending_here = 0
	return max_so_far
```

Источник: MBPP `sanitized/test`, task_id 286, идентификатор `mbpp-286`.

## Задача 46. Write a python function to find quotient of two numbers (rounded down to the nearest…

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function to find quotient of two numbers (rounded down to the nearest integer).

Tests:

```python
assert find(10,3) == 3
assert find(4,2) == 2
assert find(20,5) == 4
```

**Ответ**

```python
def find(n,m):  
    q = n//m 
    return (q)
```

Источник: MBPP `sanitized/test`, task_id 292, идентификатор `mbpp-292`.

## Задача 47. Write a function to find the third side of a right angled triangle.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to find the third side of a right angled triangle.

Tests:

```python
assert otherside_rightangle(7,8)==10.63014581273465
assert otherside_rightangle(3,4)==5
assert otherside_rightangle(7,15)==16.55294535724685
```

**Ответ**

```python
import math
def otherside_rightangle(w,h):
  s=math.sqrt((w*w)+(h*h))
  return s
```

Источник: MBPP `sanitized/test`, task_id 293, идентификатор `mbpp-293`.

## Задача 48. Write a function to find the maximum value in a given heterogeneous list.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to find the maximum value in a given heterogeneous list.

Tests:

```python
assert max_val(['Python', 3, 2, 4, 5, 'version'])==5
assert max_val(['Python', 15, 20, 25])==25
assert max_val(['Python', 30, 20, 40, 50, 'version'])==50
```

**Ответ**

```python
def max_val(listval):
     max_val = max(i for i in listval if isinstance(i, int)) 
     return(max_val)
```

Источник: MBPP `sanitized/test`, task_id 294, идентификатор `mbpp-294`.

## Задача 49. Write a function to find the count of all binary sequences of length 2n such that sum of…

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to find the count of all binary sequences of length 2n such that sum of first n bits is same as sum of last n bits.

Tests:

```python
assert math.isclose(count_binary_seq(1), 2.0, rel_tol=0.001)
assert math.isclose(count_binary_seq(2), 6.0, rel_tol=0.001)
assert math.isclose(count_binary_seq(3), 20.0, rel_tol=0.001)
```

**Ответ**

```python
def count_binary_seq(n): 
	nCr = 1
	res = 1
	for r in range(1, n + 1): 
		nCr = (nCr * (n + 1 - r)) / r 
		res += nCr * nCr 
	return res
```

Источник: MBPP `sanitized/test`, task_id 300, идентификатор `mbpp-300`, импорты для тестов: import math.

## Задача 50. Write a function to find the depth of a dictionary.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to find the depth of a dictionary.

Tests:

```python
assert dict_depth({'a':1, 'b': {'c': {'d': {}}}})==4
assert dict_depth({'a':1, 'b': {'c':'python'}})==2
assert dict_depth({1: 'Sun', 2: {3: {4:'Mon'}}})==3
```

**Ответ**

```python
def dict_depth(d):
    if isinstance(d, dict):
        return 1 + (max(map(dict_depth, d.values())) if d else 0)
    return 0
```

Источник: MBPP `sanitized/test`, task_id 301, идентификатор `mbpp-301`.

## Задача 51. Write a function to find the maximum sum of increasing subsequence from prefix until ith…

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to find the maximum sum of increasing subsequence from prefix until ith index and also including a given kth element which is after i, i.e., k > i .

Tests:

```python
assert max_sum_increasing_subseq([1, 101, 2, 3, 100, 4, 5 ], 7, 4, 6) == 11
assert max_sum_increasing_subseq([1, 101, 2, 3, 100, 4, 5 ], 7, 2, 5) == 7
assert max_sum_increasing_subseq([11, 15, 19, 21, 26, 28, 31], 7, 2, 4) == 71
```

**Ответ**

```python
def max_sum_increasing_subseq(a, n, index, k):
	dp = [[0 for i in range(n)] 
			for i in range(n)]
	for i in range(n):
		if a[i] > a[0]:
			dp[0][i] = a[i] + a[0]
		else:
			dp[0][i] = a[i]
	for i in range(1, n):
		for j in range(n):
			if a[j] > a[i] and j > i:
				if dp[i - 1][i] + a[j] > dp[i - 1][j]:
					dp[i][j] = dp[i - 1][i] + a[j]
				else:
					dp[i][j] = dp[i - 1][j]
			else:
				dp[i][j] = dp[i - 1][j]
	return dp[index][k]
```

Источник: MBPP `sanitized/test`, task_id 306, идентификатор `mbpp-306`.

## Задача 52. Write a python function to find the maximum of two numbers.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function to find the maximum of two numbers.

Tests:

```python
assert maximum(5,10) == 10
assert maximum(-1,-2) == -1
assert maximum(9,7) == 9
```

**Ответ**

```python
def maximum(a,b):   
    if a >= b: 
        return a 
    else: 
        return b
```

Источник: MBPP `sanitized/test`, task_id 309, идентификатор `mbpp-309`.

## Задача 53. Write a python function to set the left most unset bit.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function to set the left most unset bit.

Tests:

```python
assert set_left_most_unset_bit(10) == 14
assert set_left_most_unset_bit(12) == 14
assert set_left_most_unset_bit(15) == 15
```

**Ответ**

```python
def set_left_most_unset_bit(n): 
    if not (n & (n + 1)): 
        return n 
    pos, temp, count = 0, n, 0 
    while temp: 
        if not (temp & 1): 
            pos = count      
        count += 1; temp>>=1
    return (n | (1 << (pos)))
```

Источник: MBPP `sanitized/test`, task_id 311, идентификатор `mbpp-311`.

## Задача 54. Write a function to find the volume of a cone.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to find the volume of a cone.

Tests:

```python
assert math.isclose(volume_cone(5,12), 314.15926535897927, rel_tol=0.001)
assert math.isclose(volume_cone(10,15), 1570.7963267948965, rel_tol=0.001)
assert math.isclose(volume_cone(19,17), 6426.651371693521, rel_tol=0.001)
```

**Ответ**

```python
import math
def volume_cone(r,h):
  volume = (1.0/3) * math.pi * r * r * h
  return volume
```

Источник: MBPP `sanitized/test`, task_id 312, идентификатор `mbpp-312`, импорты для тестов: import math.

## Задача 55. Write a python function to find the highest power of 2 that is less than or equal to n.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function to find the highest power of 2 that is less than or equal to n.

Tests:

```python
assert highest_Power_of_2(10) == 8
assert highest_Power_of_2(19) == 16
assert highest_Power_of_2(32) == 32
```

**Ответ**

```python
def highest_Power_of_2(n): 
    res = 0 
    for i in range(n, 0, -1): 
        if ((i & (i - 1)) == 0): 
            res = i 
            break 
    return res
```

Источник: MBPP `sanitized/test`, task_id 388, идентификатор `mbpp-388`.

## Задача 56. Write a function to find the n'th lucas number.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to find the n'th lucas number.

Tests:

```python
assert find_lucas(9) == 76
assert find_lucas(4) == 7
assert find_lucas(3) == 4
```

**Ответ**

```python
def find_lucas(n): 
	if (n == 0): 
		return 2
	if (n == 1): 
		return 1
	return find_lucas(n - 1) + find_lucas(n - 2)
```

Источник: MBPP `sanitized/test`, task_id 389, идентификатор `mbpp-389`.

## Задача 57. Write a function to check if given tuple contains no duplicates.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to check if given tuple contains no duplicates.

Tests:

```python
assert check_distinct((1, 4, 5, 6, 1, 4)) == False
assert check_distinct((1, 4, 5, 6)) == True
assert check_distinct((2, 3, 4, 5, 6)) == True
```

**Ответ**

```python
def check_distinct(test_tup):
  res = True
  temp = set()
  for ele in test_tup:
    if ele in temp:
      res = False
      break
    temp.add(ele)
  return res
```

Источник: MBPP `sanitized/test`, task_id 394, идентификатор `mbpp-394`.

## Задача 58. Write a python function to find the first non-repeated character in a given string.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function to find the first non-repeated character in a given string.

Tests:

```python
assert first_non_repeating_character("abcabc") == None
assert first_non_repeating_character("abc") == "a"
assert first_non_repeating_character("ababc") == "c"
```

**Ответ**

```python
def first_non_repeating_character(str1):
  char_order = []
  ctr = {}
  for c in str1:
    if c in ctr:
      ctr[c] += 1
    else:
      ctr[c] = 1 
      char_order.append(c)
  for c in char_order:
    if ctr[c] == 1:
      return c
  return None
```

Источник: MBPP `sanitized/test`, task_id 395, идентификатор `mbpp-395`.

## Задача 59. Write a function to find the median of three numbers.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to find the median of three numbers.

Tests:

```python
assert median_numbers(25,55,65)==55.0
assert median_numbers(20,10,30)==20.0
assert median_numbers(15,45,75)==45.0
```

**Ответ**

```python
def median_numbers(a,b,c):
 if a > b:
    if a < c:
        median = a
    elif b > c:
        median = b
    else:
        median = c
 else:
    if a > c:
        median = a
    elif b < c:
        median = b
    else:
        median = c
 return median
```

Источник: MBPP `sanitized/test`, task_id 397, идентификатор `mbpp-397`.

## Задача 60. Write a function to perform the mathematical bitwise xor operation across the given…

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to perform the mathematical bitwise xor operation across the given tuples.

Tests:

```python
assert bitwise_xor((10, 4, 6, 9), (5, 2, 3, 3)) == (15, 6, 5, 10)
assert bitwise_xor((11, 5, 7, 10), (6, 3, 4, 4)) == (13, 6, 3, 14)
assert bitwise_xor((12, 6, 8, 11), (7, 4, 5, 6)) == (11, 2, 13, 13)
```

**Ответ**

```python
def bitwise_xor(test_tup1, test_tup2):
  res = tuple(ele1 ^ ele2 for ele1, ele2 in zip(test_tup1, test_tup2))
  return (res)
```

Источник: MBPP `sanitized/test`, task_id 399, идентификатор `mbpp-399`.

## Задача 61. Write a python function to find the minimum of two numbers.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function to find the minimum of two numbers.

Tests:

```python
assert minimum(1,2) == 1
assert minimum(-5,-4) == -5
assert minimum(0,0) == 0
```

**Ответ**

```python
def minimum(a,b):   
    if a <= b: 
        return a 
    else: 
        return b
```

Источник: MBPP `sanitized/test`, task_id 404, идентификатор `mbpp-404`.

## Задача 62. Write a function to find the minimum product from the pairs of tuples within a given list.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to find the minimum product from the pairs of tuples within a given list.

Tests:

```python
assert min_product_tuple([(2, 7), (2, 6), (1, 8), (4, 9)] )==8
assert min_product_tuple([(10,20), (15,2), (5,10)] )==30
assert min_product_tuple([(11,44), (10,15), (20,5), (12, 9)] )==100
```

**Ответ**

```python
def min_product_tuple(list1):
    result_min = min([abs(x * y) for x, y in list1] )
    return result_min
```

Источник: MBPP `sanitized/test`, task_id 409, идентификатор `mbpp-409`.

## Задача 63. Write a function to extract only the rear index element of each string in the given tuple.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to extract only the rear index element of each string in the given tuple.

Tests:

```python
assert extract_rear(('Mers', 'for', 'Vers') ) == ['s', 'r', 's']
assert extract_rear(('Avenge', 'for', 'People') ) == ['e', 'r', 'e']
assert extract_rear(('Gotta', 'get', 'go') ) == ['a', 't', 'o']
```

**Ответ**

```python
def extract_rear(test_tuple):
  res = list(sub[len(sub) - 1] for sub in test_tuple)
  return (res)
```

Источник: MBPP `sanitized/test`, task_id 424, идентификатор `mbpp-424`.

## Задача 64. Write a function to count the number of sublists containing a particular element.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to count the number of sublists containing a particular element.

Tests:

```python
assert count_element_in_list([[1, 3], [5, 7], [1, 11], [1, 15, 7]],1)==3
assert count_element_in_list([['A', 'B'], ['A', 'C'], ['A', 'D', 'E'], ['B', 'C', 'D']],'A')==3
assert count_element_in_list([['A', 'B'], ['A', 'C'], ['A', 'D', 'E'], ['B', 'C', 'D']],'E')==1
```

**Ответ**

```python
def count_element_in_list(list1, x): 
    ctr = 0
    for i in range(len(list1)): 
        if x in list1[i]: 
            ctr+= 1          
    return ctr
```

Источник: MBPP `sanitized/test`, task_id 425, идентификатор `mbpp-425`.

## Задача 65. Write a function to convert a date of yyyy-mm-dd format to dd-mm-yyyy format.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to convert a date of yyyy-mm-dd format to dd-mm-yyyy format.

Tests:

```python
assert change_date_format("2026-01-02") == '02-01-2026'
assert change_date_format("2020-11-13") == '13-11-2020'
assert change_date_format("2021-04-26") == '26-04-2021'
```

**Ответ**

```python
import re
def change_date_format(dt):
        return re.sub(r'(\d{4})-(\d{1,2})-(\d{1,2})', '\\3-\\2-\\1', dt)
```

Источник: MBPP `sanitized/test`, task_id 427, идентификатор `mbpp-427`.

## Задача 66. Write a function that matches a string that has an a followed by one or more b's.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function that matches a string that has an a followed by one or more b's.

Tests:

```python
assert text_match_one("ac")==False
assert text_match_one("dc")==False
assert text_match_one("abba")==True
```

**Ответ**

```python
import re
def text_match_one(text):
        patterns = 'ab+?'
        if re.search(patterns,  text):
                return True
        else:
                return False
```

Источник: MBPP `sanitized/test`, task_id 434, идентификатор `mbpp-434`.

## Задача 67. Write a function to perform index wise multiplication of tuple elements in the given two…

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to perform index wise multiplication of tuple elements in the given two tuples.

Tests:

```python
assert index_multiplication(((1, 3), (4, 5), (2, 9), (1, 10)),((6, 7), (3, 9), (1, 1), (7, 3)) ) == ((6, 21), (12, 45), (2, 9), (7, 30))
assert index_multiplication(((2, 4), (5, 6), (3, 10), (2, 11)),((7, 8), (4, 10), (2, 2), (8, 4)) ) == ((14, 32), (20, 60), (6, 20), (16, 44))
assert index_multiplication(((3, 5), (6, 7), (4, 11), (3, 12)),((8, 9), (5, 11), (3, 3), (9, 5)) ) == ((24, 45), (30, 77), (12, 33), (27, 60))
```

**Ответ**

```python
def index_multiplication(test_tup1, test_tup2):
  res = tuple(tuple(a * b for a, b in zip(tup1, tup2))
   for tup1, tup2 in zip(test_tup1, test_tup2))
  return (res)
```

Источник: MBPP `sanitized/test`, task_id 445, идентификатор `mbpp-445`.

## Задача 68. Write a python function to count the occurence of all elements of list in a tuple.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function to count the occurence of all elements of list in a tuple.

Tests:

```python
assert count_Occurrence(('a', 'a', 'c', 'b', 'd'),['a', 'b'] ) == 3
assert count_Occurrence((1, 2, 3, 1, 4, 6, 7, 1, 4),[1, 4, 7]) == 6
assert count_Occurrence((1,2,3,4,5,6),[1,2]) == 2
```

**Ответ**

```python
from collections import Counter 
def count_Occurrence(tup, lst): 
    count = 0
    for item in tup: 
        if item in lst: 
            count+= 1 
    return count
```

Источник: MBPP `sanitized/test`, task_id 446, идентификатор `mbpp-446`.

## Задача 69. Write a function to extract specified size of strings from a given list of string values.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to extract specified size of strings from a given list of string values.

Tests:

```python
assert extract_string(['Python', 'list', 'exercises', 'practice', 'solution'] ,8)==['practice', 'solution']
assert extract_string(['Python', 'list', 'exercises', 'practice', 'solution'] ,6)==['Python']
assert extract_string(['Python', 'list', 'exercises', 'practice', 'solution'] ,9)==['exercises']
```

**Ответ**

```python
def extract_string(str, l):
    result = [e for e in str if len(e) == l] 
    return result
```

Источник: MBPP `sanitized/test`, task_id 450, идентификатор `mbpp-450`.

## Задача 70. Write a function to remove all whitespaces from the given string.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to remove all whitespaces from the given string.

Tests:

```python
assert remove_whitespaces(' Google    Flutter ') == 'GoogleFlutter'
assert remove_whitespaces(' Google    Dart ') == 'GoogleDart'
assert remove_whitespaces(' iOS    Swift ') == 'iOSSwift'
```

**Ответ**

```python
import re
def remove_whitespaces(text1):
  return (re.sub(r'\s+', '',text1))
```

Источник: MBPP `sanitized/test`, task_id 451, идентификатор `mbpp-451`.

## Задача 71. Write a function to check whether the given month number contains 31 days or not.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to check whether the given month number contains 31 days or not.

Tests:

```python
assert check_monthnumb_number(5)==True
assert check_monthnumb_number(2)==False
assert check_monthnumb_number(6)==False
```

**Ответ**

```python
def check_monthnumb_number(monthnum2):
  if(monthnum2==1 or monthnum2==3 or monthnum2==5 or monthnum2==7 or monthnum2==8 or monthnum2==10 or monthnum2==12):
    return True
  else:
    return False
```

Источник: MBPP `sanitized/test`, task_id 455, идентификатор `mbpp-455`.

## Задача 72. Write a python function to find the sublist having minimum length.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function to find the sublist having minimum length.

Tests:

```python
assert Find_Min([[1],[1,2],[1,2,3]]) == [1]
assert Find_Min([[1,1],[1,1,1],[1,2,7,8]]) == [1,1]
assert Find_Min([['x'],['x','y'],['x','y','z']]) == ['x']
```

**Ответ**

```python
def Find_Min(lst): 
    return min(lst, key=len)
```

Источник: MBPP `sanitized/test`, task_id 457, идентификатор `mbpp-457`.

## Задача 73. Write a function to remove uppercase substrings from a given string.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to remove uppercase substrings from a given string.

Tests:

```python
assert remove_uppercase('cAstyoUrFavoRitETVshoWs') == 'cstyoravoitshos'
assert remove_uppercase('wAtchTheinTernEtrAdIo') == 'wtchheinerntrdo'
assert remove_uppercase('VoicESeaRchAndreComMendaTionS') == 'oiceachndreomendaion'
```

**Ответ**

```python
import re
def remove_uppercase(str1):
  return re.sub('[A-Z]', '', str1)
```

Источник: MBPP `sanitized/test`, task_id 459, идентификатор `mbpp-459`.

## Задача 74. Write a python function to find the product of the array multiplication modulo n.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a python function to find the product of the array multiplication modulo n.

Tests:

```python
assert find_remainder([ 100, 10, 5, 25, 35, 14 ],11) ==9
assert find_remainder([1,1,1],1) == 0
assert find_remainder([1,2,1],2) == 0
```

**Ответ**

```python
def find_remainder(arr, n): 
    mul = 1
    for i in range(len(arr)):  
        mul = (mul * (arr[i] % n)) % n 
    return mul % n
```

Источник: MBPP `sanitized/test`, task_id 471, идентификатор `mbpp-471`.

## Задача 75. Write a function to remove lowercase substrings from a given string.

**Задание**

Write a Python function that solves the task below. Your code must pass all the tests listed with it. Return only Python code, without explanations and without Markdown.

Task: Write a function to remove lowercase substrings from a given string.

Tests:

```python
assert remove_lowercase("PYTHon")==('PYTH')
assert remove_lowercase("FInD")==('FID')
assert remove_lowercase("STRinG")==('STRG')
```

**Ответ**

```python
import re
def remove_lowercase(str1):
 return re.sub('[a-z]', '', str1)
```

Источник: MBPP `sanitized/test`, task_id 478, идентификатор `mbpp-478`.
