; Night operation of one service van (Week 12, PDDL / STRIPS).
; Capacity is modelled with slot objects (pure STRIPS, no numeric fluents).
(define (domain scooter-night-ops)
  (:requirements :strips :typing)
  (:types location van scooter slot)

  (:predicates
    (van-at ?v - van ?l - location)
    (road ?from - location ?to - location)
    (scooter-at ?s - scooter ?l - location)
    (in-van ?s - scooter ?v - van)
    (slot-of ?k - slot ?v - van)
    (free ?k - slot)
    (holds ?k - slot ?s - scooter)
    (hub ?l - location)
    (low ?s - scooter)
    (charged ?s - scooter))

  (:action drive
    :parameters (?v - van ?from - location ?to - location)
    :precondition (and (van-at ?v ?from) (road ?from ?to))
    :effect (and (not (van-at ?v ?from)) (van-at ?v ?to)))

  (:action load
    :parameters (?v - van ?s - scooter ?l - location ?k - slot)
    :precondition (and (van-at ?v ?l) (scooter-at ?s ?l) (slot-of ?k ?v) (free ?k))
    :effect (and (not (scooter-at ?s ?l)) (not (free ?k))
                 (in-van ?s ?v) (holds ?k ?s)))

  (:action unload
    :parameters (?v - van ?s - scooter ?l - location ?k - slot)
    :precondition (and (van-at ?v ?l) (in-van ?s ?v) (holds ?k ?s) (slot-of ?k ?v))
    :effect (and (not (in-van ?s ?v)) (not (holds ?k ?s))
                 (free ?k) (scooter-at ?s ?l)))

  (:action charge
    :parameters (?s - scooter ?l - location)
    :precondition (and (scooter-at ?s ?l) (hub ?l) (low ?s))
    :effect (and (not (low ?s)) (charged ?s)))
)
