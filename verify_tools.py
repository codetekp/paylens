import tools

day10 = tools.fee_ids_for_merchant("Belles_cookbook_store", 10, 10)
expected_day10 = {741, 709, 454, 813, 381, 536, 473, 572, 477, 286}
print("Day 10:", day10)
print("Day 10 matches DABstep:", set(day10) == expected_day10)

march = tools.fee_ids_for_merchant("Belles_cookbook_store", 60, 90)
expected_march = {384, 394, 276, 150, 536, 286, 163, 36, 680, 939, 428, 813, 556,
                  51, 53, 572, 960, 64, 709, 454, 595, 725, 473, 347, 477, 608,
                  868, 741, 231, 107, 626, 249, 123, 381}
print("March:", march)
print("March matches DABstep:", set(march) == expected_march)
