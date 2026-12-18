import React, { memo } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { Marker } from 'react-native-maps';
import { CATEGORY, Place } from '../places';

export const PlaceMarker = memo(function PlaceMarker(props: {
  place: Place;
  selected: boolean;
  onPress: (p: Place) => void;
}) {
  const { place, selected, onPress } = props;
  const color = CATEGORY[place.category].color;
  return (
    <Marker
      coordinate={place.coord}
      identifier={place.id}
      onPress={() => onPress(place)}
      zIndex={selected ? 1000 : 1}
      accessibilityLabel={`${place.name}, ${place.kind}`}
    >
      <View style={[styles.pin, { backgroundColor: color }, selected && styles.selected]}>
        <Text style={selected ? styles.emojiBig : styles.emoji}>{place.emoji}</Text>
      </View>
    </Marker>
  );
});

export function DestinationMarker({ place }: { place: Place }) {
  const color = CATEGORY[place.category].color;
  return (
    <Marker coordinate={place.coord} zIndex={1000} accessibilityLabel={`Destination: ${place.name}`}>
      <View style={styles.flagWrap}>
        <View style={[styles.pin, styles.selected, { backgroundColor: color }]}>
          <Text style={styles.emojiBig}>{place.emoji}</Text>
        </View>
        <View style={[styles.stem, { backgroundColor: color }]} />
      </View>
    </Marker>
  );
}

const styles = StyleSheet.create({
  pin: {
    width: 30,
    height: 30,
    borderRadius: 15,
    alignItems: 'center',
    justifyContent: 'center',
    borderWidth: 2,
    borderColor: '#FFFFFF',
    shadowColor: '#000',
    shadowOpacity: 0.25,
    shadowRadius: 3,
    shadowOffset: { width: 0, height: 1 },
  },
  selected: { width: 44, height: 44, borderRadius: 22, borderWidth: 3 },
  emoji: { fontSize: 15 },
  emojiBig: { fontSize: 22 },
  flagWrap: { alignItems: 'center' },
  stem: { width: 3, height: 10, marginTop: -2, borderRadius: 2 },
});
