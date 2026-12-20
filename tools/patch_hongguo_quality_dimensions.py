"""Keep encoded dimensions independent of advertised quality selection."""
import re

OLD = '''		if match := miniReelDefinitionRE.FindStringSubmatch(definition); len(match) > 1 {
			height, _ = strconv.Atoi(match[1])
		}
		quality := ""
		if height > 0 {
			quality = strconv.Itoa(height) + "P"
		}'''
NEW = '''		qualityHeight := height
		if match := miniReelDefinitionRE.FindStringSubmatch(definition); len(match) > 1 {
			qualityHeight, _ = strconv.Atoi(match[1])
		}
		if height == 0 {
			height = qualityHeight
		}
		quality := ""
		if qualityHeight > 0 {
			quality = strconv.Itoa(qualityHeight) + "P"
		}'''
HELPER = '''func miniReelQualityHeight(option miniReelOption) int {
	if match := miniReelDefinitionRE.FindStringSubmatch(option.Quality); len(match) > 1 {
		height, _ := strconv.Atoi(match[1])
		return height
	}
	return option.Height
}

'''


def patch(source):
    if HELPER in source and NEW in source:
        return source
    if 'func miniReelQualityHeight(' in source or 'qualityHeight := height' in source:
        raise ValueError('Quality dimensions patch is partially applied')
    if source.count(OLD) != 1 or source.count('func miniReelQualities(') != 1:
        raise ValueError('Unexpected quality dimensions contract')
    source = source.replace(OLD, NEW).replace('func miniReelQualities(', HELPER + 'func miniReelQualities(', 1)
    for name in ('miniReelQualities', 'chooseMiniReelOption'):
        block = re.search(r'func ' + name + r'\([^\n]*\{.*?\n\}', source, re.S)
        if not block or 'option.Height' not in block.group():
            raise ValueError('Unexpected quality ranking function: ' + name)
        updated = block.group().replace('option.Height', 'miniReelQualityHeight(option)').replace('best.Height', 'miniReelQualityHeight(best)')
        source = source[:block.start()] + updated + source[block.end():]
    return source
